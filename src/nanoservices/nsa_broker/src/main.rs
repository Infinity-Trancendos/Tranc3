//! NSA — Nanoservice Architecture Broker
//! =======================================
//! State-containerized nanoservices sharing memory via high-speed IPC
//! (Inter-Process Communication) rather than network calls, reducing
//! latency to near-zero.
//!
//! Architecture:
//!   - Shared memory segments (/dev/shm/nsa_*) for zero-copy messaging
//!   - Atomic flags for lock-free signalling between services
//!   - Ring buffer pattern for high-throughput message passing
//!   - Service registry for discovery and health monitoring
//!   - HTTP management endpoint for observability

use std::fs::OpenOptions;
use std::io;
use std::os::unix::fs::OpenOptionsExt;
use std::sync::atomic::{AtomicU32, AtomicU64, AtomicU8, Ordering};
use std::sync::Arc;

use chrono::Utc;
use dashmap::DashMap;
use memmap2::{MmapOptions, MmapRaw};
use parking_lot::Mutex;
use serde::{Deserialize, Serialize};
use tracing::{error, info, warn};
use uuid::Uuid;

// ─────────────────────────────────────────────────────────────────────────────
// Constants
// ─────────────────────────────────────────────────────────────────────────────

const SHM_DIR: &str = "/dev/shm";
const SHM_PREFIX: &str = "nsa_";
const DEFAULT_SEGMENT_SIZE: usize = 65536; // 64KB per segment
const MAX_SEGMENTS: usize = 256;
const RING_BUFFER_SLOTS: usize = 64;
const SLOT_SIZE: usize = 1024; // 1KB per slot
const POLL_INTERVAL_US: u64 = 100; // 100μs cooperative poll
const HTTP_PORT: u16 = 7780;

// ─────────────────────────────────────────────────────────────────────────────
// Types
// ─────────────────────────────────────────────────────────────────────────────

/// Unique identifier for a nanoservice
#[derive(Debug, Clone, Serialize, Deserialize, Hash, Eq, PartialEq)]
pub struct ServiceId(String);

impl ServiceId {
    pub fn new(name: &str) -> Self {
        Self(format!("NSA-{}", name.to_uppercase().replace('-', "_")))
    }

    pub fn as_str(&self) -> &str {
        &self.0
    }
}

/// Nanoservice registration record
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct NanoserviceRecord {
    pub id: ServiceId,
    pub name: String,
    pub tier: u8,
    pub pid: u32,
    pub shm_segment: String,
    pub registered_at: String,
    pub last_heartbeat: String,
    pub status: ServiceStatus,
    pub message_count: u64,
    pub error_count: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub enum ServiceStatus {
    Starting,
    Ready,
    Busy,
    Degraded,
    Offline,
}

/// Message envelope for IPC communication
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct IpcMessage {
    pub id: String,
    pub source: ServiceId,
    pub target: ServiceId,
    pub msg_type: String,
    pub payload: String,
    pub timestamp: String,
    pub priority: u8, // 0=highest, 255=lowest
    pub ttl_ms: u64,
}

impl IpcMessage {
    pub fn new(source: ServiceId, target: ServiceId, msg_type: &str, payload: &str) -> Self {
        Self {
            id: Uuid::new_v4().to_string(),
            source,
            target,
            msg_type: msg_type.to_string(),
            payload: payload.to_string(),
            timestamp: Utc::now().to_rfc3339(),
            priority: 128,
            ttl_ms: 30000, // 30s default
        }
    }
}

/// Ring buffer slot header (lives in shared memory)
#[repr(C)]
struct SlotHeader {
    /// One of the `SLOT_*` states. Only the side that moved the slot into
    /// `SLOT_WRITING` or `SLOT_READING` may touch its payload.
    state: AtomicU8,
    sequence: AtomicU64,
    length: AtomicU32,
    _padding: u32,
}

// FREE and READY keep the byte values the earlier `occupied: bool` used.
const SLOT_FREE: u8 = 0;
const SLOT_READY: u8 = 1;
const SLOT_WRITING: u8 = 2;
const SLOT_READING: u8 = 3;

const SLOT_HEADER_SIZE: usize = std::mem::size_of::<SlotHeader>();

// ─────────────────────────────────────────────────────────────────────────────
// Shared Memory Segment Manager
// ─────────────────────────────────────────────────────────────────────────────

/// Manages a shared memory segment with ring buffer semantics
pub struct ShmSegment {
    name: String,
    mmap: MmapRaw,
    slot_count: usize,
}

impl ShmSegment {
    /// Create or open a shared memory segment
    pub fn create(name: &str, slot_count: usize) -> io::Result<Self> {
        let shm_path = format!("{}/{}{}", SHM_DIR, SHM_PREFIX, name);
        let total_size = slot_count * (SLOT_HEADER_SIZE + SLOT_SIZE);

        let file = OpenOptions::new()
            .read(true)
            .write(true)
            .create(true)
            .truncate(true)
            .mode(0o600) // messages are private to the broker's user
            .open(&shm_path)?;

        file.set_len(total_size as u64)?;

        let mmap = MmapOptions::new().map_raw(&file)?;

        // Initialize all slot headers as unoccupied
        let segment = Self {
            name: name.to_string(),
            mmap,
            slot_count,
        };
        segment.initialize_slots();

        info!("Created SHM segment: {} ({} slots, {} bytes)", shm_path, slot_count, total_size);
        Ok(segment)
    }

    fn initialize_slots(&self) {
        for i in 0..self.slot_count {
            let header = self.slot_header(i);
            header.sequence.store(0, Ordering::Release);
            header.length.store(0, Ordering::Release);
            header.state.store(SLOT_FREE, Ordering::Release);
        }
    }

    fn slot_offset(&self, index: usize) -> usize {
        index * (SLOT_HEADER_SIZE + SLOT_SIZE)
    }

    fn slot_header(&self, index: usize) -> &SlotHeader {
        assert!(index < self.slot_count);
        let offset = self.slot_offset(index);
        // Every field is an atomic or never written, so a shared reference is sound.
        unsafe { &*(self.mmap.as_ptr().add(offset) as *const SlotHeader) }
    }

    fn payload_ptr(&self, index: usize) -> *mut u8 {
        let offset = self.slot_offset(index) + SLOT_HEADER_SIZE;
        unsafe { self.mmap.as_mut_ptr().add(offset) }
    }

    /// Move a slot from one state to another; false if someone else got there first.
    fn claim(header: &SlotHeader, from: u8, to: u8) -> bool {
        header
            .state
            .compare_exchange(from, to, Ordering::AcqRel, Ordering::Relaxed)
            .is_ok()
    }

    /// Write a message to the next available slot
    pub fn write_message(&self, msg: &IpcMessage) -> io::Result<usize> {
        let encoded = serde_json::to_vec(msg)
            .map_err(|e| io::Error::new(io::ErrorKind::InvalidData, e))?;

        if encoded.len() > SLOT_SIZE {
            return Err(io::Error::new(
                io::ErrorKind::InvalidInput,
                format!("Message too large: {} bytes (max {})", encoded.len(), SLOT_SIZE),
            ));
        }

        // Claim a free slot, fill it, and only then publish it to readers
        for i in 0..self.slot_count {
            let header = self.slot_header(i);
            if !Self::claim(header, SLOT_FREE, SLOT_WRITING) {
                continue;
            }
            unsafe {
                std::ptr::copy_nonoverlapping(encoded.as_ptr(), self.payload_ptr(i), encoded.len());
            }
            header.length.store(encoded.len() as u32, Ordering::Release);
            header.sequence.fetch_add(1, Ordering::AcqRel);
            header.state.store(SLOT_READY, Ordering::Release);
            return Ok(i);
        }

        Err(io::Error::new(io::ErrorKind::WouldBlock, "All slots occupied"))
    }

    /// Read and consume a message from a specific slot
    pub fn read_message(&self, slot_index: usize) -> io::Result<Option<IpcMessage>> {
        if slot_index >= self.slot_count {
            return Err(io::Error::new(io::ErrorKind::InvalidInput, "Slot index out of range"));
        }

        let header = self.slot_header(slot_index);
        if !Self::claim(header, SLOT_READY, SLOT_READING) {
            return Ok(None);
        }

        let length = header.length.load(Ordering::Acquire) as usize;
        if length == 0 || length > SLOT_SIZE {
            // Free a corrupt slot rather than leaving it occupied for ever
            header.state.store(SLOT_FREE, Ordering::Release);
            return Ok(None);
        }

        let mut buf = vec![0u8; length];
        unsafe {
            std::ptr::copy_nonoverlapping(self.payload_ptr(slot_index), buf.as_mut_ptr(), length);
        }

        // Mark slot as available
        header.state.store(SLOT_FREE, Ordering::Release);

        let msg: IpcMessage = serde_json::from_slice(&buf)
            .map_err(|e| io::Error::new(io::ErrorKind::InvalidData, e))?;

        Ok(Some(msg))
    }

    /// Get the number of occupied slots
    pub fn occupied_count(&self) -> usize {
        (0..self.slot_count)
            .filter(|&i| self.slot_header(i).state.load(Ordering::Acquire) != SLOT_FREE)
            .count()
    }

    pub fn name(&self) -> &str { &self.name }
    pub fn slot_count(&self) -> usize { self.slot_count }
}

// ─────────────────────────────────────────────────────────────────────────────
// NSA Broker — Core
// ─────────────────────────────────────────────────────────────────────────────

pub struct NsaBroker {
    segments: DashMap<String, ShmSegment>,
    registry: DashMap<ServiceId, NanoserviceRecord>,
    stats: Mutex<BrokerStats>,
}

#[derive(Debug, Default, Clone)]
pub struct BrokerStats {
    total_messages_routed: u64,
    total_errors: u64,
    segments_created: u64,
    services_registered: u64,
}

impl NsaBroker {
    pub fn new() -> Self {
        Self {
            segments: DashMap::new(),
            registry: DashMap::new(),
            stats: Mutex::new(BrokerStats::default()),
        }
    }

    /// Register a new nanoservice and allocate its SHM segment
    pub fn register_service(
        &self,
        name: &str,
        tier: u8,
        pid: u32,
    ) -> io::Result<ServiceId> {
        let id = ServiceId::new(name);
        let segment_name = format!("{}_seg", name.to_lowercase().replace('-', "_"));

        if !self.segments.contains_key(&segment_name) && self.segments.len() >= MAX_SEGMENTS {
            return Err(io::Error::new(
                io::ErrorKind::Other,
                format!("Segment limit reached ({MAX_SEGMENTS})"),
            ));
        }

        // Create dedicated SHM segment for this service
        let segment = ShmSegment::create(&segment_name, RING_BUFFER_SLOTS)?;

        let record = NanoserviceRecord {
            id: id.clone(),
            name: name.to_string(),
            tier,
            pid,
            shm_segment: segment_name.clone(),
            registered_at: Utc::now().to_rfc3339(),
            last_heartbeat: Utc::now().to_rfc3339(),
            status: ServiceStatus::Ready,
            message_count: 0,
            error_count: 0,
        };

        self.segments.insert(segment_name, segment);
        self.registry.insert(id.clone(), record);

        let mut stats = self.stats.lock();
        stats.segments_created += 1;
        stats.services_registered += 1;

        info!("Registered nanoservice: {} (tier={}, pid={})", id.as_str(), tier, pid);
        Ok(id)
    }

    /// Send a message from one service to another via shared memory
    pub fn send_message(&self, msg: &IpcMessage) -> io::Result<()> {
        let result = self.deliver(msg);
        let mut stats = self.stats.lock();
        match &result {
            Ok(()) => stats.total_messages_routed += 1,
            Err(_) => stats.total_errors += 1,
        }
        result
    }

    fn deliver(&self, msg: &IpcMessage) -> io::Result<()> {
        // Find the target service's segment
        let target = self.registry.get(&msg.target);
        if target.is_none() {
            warn!("Target service not found: {}", msg.target.as_str());
            return Err(io::Error::new(
                io::ErrorKind::NotFound,
                format!("Service {} not registered", msg.target.as_str()),
            ));
        }

        let target = target.unwrap();
        let segment_name = &target.shm_segment;

        let segment = self.segments.get(segment_name);
        if segment.is_none() {
            return Err(io::Error::new(
                io::ErrorKind::NotFound,
                format!("SHM segment {} not found", segment_name),
            ));
        }

        let segment = segment.unwrap();
        segment.write_message(msg)?;
        Ok(())
    }

    /// Read the next message from a service's segment
    pub fn read_message(&self, service_id: &ServiceId) -> io::Result<Option<IpcMessage>> {
        let target = self.registry.get(service_id);
        if target.is_none() {
            return Err(io::Error::new(
                io::ErrorKind::NotFound,
                format!("Service {} not registered", service_id.as_str()),
            ));
        }

        let segment_name = target.unwrap().shm_segment.clone();
        let segment = self.segments.get(&segment_name);
        if segment.is_none() {
            return Err(io::Error::new(
                io::ErrorKind::NotFound,
                format!("SHM segment {} not found", segment_name),
            ));
        }

        let segment = segment.unwrap();
        // Scan for the first occupied slot
        for i in 0..segment.slot_count() {
            if let Some(msg) = segment.read_message(i)? {
                return Ok(Some(msg));
            }
        }
        Ok(None)
    }

    /// Update heartbeat for a service
    pub fn heartbeat(&self, service_id: &ServiceId) -> io::Result<()> {
        let mut record = self.registry.get_mut(service_id).ok_or_else(|| {
            io::Error::new(io::ErrorKind::NotFound, "Service not found")
        })?;
        record.last_heartbeat = Utc::now().to_rfc3339();
        record.status = ServiceStatus::Ready;
        Ok(())
    }

    /// Get all registered services
    pub fn list_services(&self) -> Vec<NanoserviceRecord> {
        self.registry.iter().map(|r| r.value().clone()).collect()
    }

    /// Get broker statistics
    pub fn get_stats(&self) -> BrokerStats {
        self.stats.lock().clone()
    }

    /// Health check — verify all segments are accessible
    pub fn health_check(&self) -> bool {
        self.segments.iter().all(|s| s.value().occupied_count() < s.value().slot_count())
    }
}

// ─────────────────────────────────────────────────────────────────────────────
// HTTP Management Endpoint
// ─────────────────────────────────────────────────────────────────────────────

async fn serve_http(broker: Arc<NsaBroker>) -> io::Result<()> {
    use hyper::server::conn::http1;
    use hyper::service::service_fn;
    use hyper_util::rt::TokioIo;
    use std::net::{IpAddr, SocketAddr};
    use tokio::net::TcpListener;

    // NSA_HTTP_PORT is already set by flux/base/configmaps.yaml
    let host: IpAddr = env_or("NSA_HTTP_HOST", IpAddr::from([0, 0, 0, 0]))?;
    let port: u16 = env_or("NSA_HTTP_PORT", HTTP_PORT)?;
    let addr = SocketAddr::new(host, port);
    let listener = TcpListener::bind(addr).await?;

    info!("NSA Broker HTTP endpoint listening on {}", addr);

    loop {
        // One failed connection (aborted, out of file handles) must not end the endpoint
        let stream = match listener.accept().await {
            Ok((stream, _)) => stream,
            Err(err) => {
                error!("HTTP accept error: {:?}", err);
                tokio::time::sleep(std::time::Duration::from_millis(100)).await;
                continue;
            }
        };
        let broker = Arc::clone(&broker);

        tokio::spawn(async move {
            // Answered per request, so a kept-alive connection never sees stale data
            let service = service_fn(move |req: hyper::Request<hyper::body::Incoming>| {
                let response = respond(&broker, req.uri().path());
                async move { Ok::<_, std::convert::Infallible>(response) }
            });
            if let Err(err) = http1::Builder::new()
                .serve_connection(TokioIo::new(stream), service)
                .await
            {
                error!("HTTP connection error: {:?}", err);
            }
        });
    }
}

/// Read a setting from the environment; a value that does not parse is an error.
fn env_or<T: std::str::FromStr>(name: &str, default: T) -> io::Result<T> {
    match std::env::var(name) {
        Ok(raw) => raw.parse().map_err(|_| {
            io::Error::new(io::ErrorKind::InvalidInput, format!("{name} is not valid: {raw}"))
        }),
        Err(_) => Ok(default),
    }
}

/// Build the response for one management request.
fn respond(
    broker: &NsaBroker,
    path: &str,
) -> hyper::Response<http_body_util::Full<hyper::body::Bytes>> {
    use http_body_util::Full;
    use hyper::body::Bytes;
    use hyper::Response;

    let (status, body) = match path {
        "/health" => {
            let healthy = broker.health_check();
            let body = serde_json::json!({
                "status": if healthy { "healthy" } else { "degraded" },
                "timestamp": Utc::now().to_rfc3339(),
            });
            (if healthy { 200 } else { 503 }, body)
        }
        "/services" => {
            let services = broker.list_services();
            (200, serde_json::json!({ "count": services.len(), "services": services }))
        }
        "/stats" => {
            let stats = broker.get_stats();
            let body = serde_json::json!({
                "messages_routed": stats.total_messages_routed,
                "total_errors": stats.total_errors,
                "segments_created": stats.segments_created,
                "services_registered": stats.services_registered,
            });
            (200, body)
        }
        _ => (404, serde_json::json!({ "error": "Not Found" })),
    };

    Response::builder()
        .status(status)
        .header("content-type", "application/json")
        .body(Full::new(Bytes::from(body.to_string())))
        .expect("static status and header are always valid")
}

// ─────────────────────────────────────────────────────────────────────────────
// Main
// ─────────────────────────────────────────────────────────────────────────────

#[tokio::main]
async fn main() -> io::Result<()> {
    tracing_subscriber::fmt()
        .with_env_filter("nsa_broker=info")
        .init();

    info!("╔══════════════════════════════════════════════════╗");
    info!("║  NSA Broker — Nanoservice Architecture          ║");
    info!("║  Shared Memory IPC / Zero-Copy Messaging        ║");
    info!("╚══════════════════════════════════════════════════╝");

    let broker = NsaBroker::new();

    // Register built-in services
    broker.register_service("sentinel_station", 1, std::process::id())?;
    broker.register_service("infinity_bridge", 3, std::process::id())?;
    broker.register_service("nexus_bridge", 4, std::process::id())?;
    broker.register_service("hive_bridge", 5, std::process::id())?;

    info!("Built-in services registered. Starting HTTP endpoint...");

    serve_http(Arc::new(broker)).await
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::time::{Duration, Instant};

    /// A broker with one service under a unique name, removed from /dev/shm on drop.
    struct Fixture {
        broker: Arc<NsaBroker>,
        id: ServiceId,
        name: String,
    }

    impl Fixture {
        fn new() -> Self {
            let name = format!("t{}", Uuid::new_v4().simple());
            let broker = Arc::new(NsaBroker::new());
            let id = broker.register_service(&name, 5, 1).unwrap();
            Self { broker, id, name }
        }

        fn message(&self, payload: &str) -> IpcMessage {
            IpcMessage::new(ServiceId::new("sender"), self.id.clone(), "test", payload)
        }
    }

    impl Drop for Fixture {
        fn drop(&mut self) {
            let _ = std::fs::remove_file(format!("{SHM_DIR}/{SHM_PREFIX}{}_seg", self.name));
        }
    }

    #[test]
    fn full_segment_rejects_then_recovers() {
        let f = Fixture::new();
        for _ in 0..RING_BUFFER_SLOTS {
            f.broker.send_message(&f.message("x")).unwrap();
        }
        let err = f.broker.send_message(&f.message("x")).unwrap_err();
        assert_eq!(err.kind(), io::ErrorKind::WouldBlock);
        assert_eq!(f.broker.get_stats().total_errors, 1);
        assert!(!f.broker.health_check());
        assert!(f.broker.read_message(&f.id).unwrap().is_some());
        f.broker.send_message(&f.message("y")).unwrap();
    }

    #[test]
    fn concurrent_writers_and_readers_lose_and_duplicate_nothing() {
        let f = Fixture::new();
        let total = 4 * 500;
        let seen = Mutex::new(std::collections::HashSet::new());
        let deadline = Instant::now() + Duration::from_secs(30);

        std::thread::scope(|scope| {
            for w in 0..4 {
                let f = &f;
                scope.spawn(move || {
                    for n in 0..500 {
                        let msg = f.message(&format!("{w}-{n}"));
                        while let Err(err) = f.broker.send_message(&msg) {
                            assert_eq!(err.kind(), io::ErrorKind::WouldBlock, "{err}");
                            assert!(Instant::now() < deadline, "writer timed out");
                            std::thread::yield_now();
                        }
                    }
                });
            }
            for _ in 0..4 {
                scope.spawn(|| {
                    while seen.lock().len() < total {
                        assert!(Instant::now() < deadline, "reader timed out");
                        match f.broker.read_message(&f.id).unwrap() {
                            Some(msg) => assert!(seen.lock().insert(msg.payload), "duplicate"),
                            None => std::thread::yield_now(),
                        }
                    }
                });
            }
        });

        assert_eq!(seen.lock().len(), total);
    }
}
