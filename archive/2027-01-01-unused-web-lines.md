# Unused web lines removed on 1 January 2027

Removed because nothing referred to them (CodeQL "unused variable or import").
Kept here for human review.

## web/src/pages/LangChainPage.tsx
`GitBranch` in the `lucide-react` import.

## web/src/pages/TheDutchyPage.tsx
```ts
const API = (import.meta.env.VITE_API_URL as string | undefined) ?? 'http://localhost:8000'
const DUTCHY_API = API.replace(/:\d+$/, ':8061')

  const parseTags = (raw: string): string[] => {
    try { return JSON.parse(raw) } catch { return [] }
  }
```

## web/src/pages/TheLabPage.tsx
```ts
const API = (import.meta.env.VITE_API_URL as string | undefined) ?? 'http://localhost:8000'
const LAB_API = API.replace(/:\d+$/, ':8055')
```

## workers/nexus-ws-rs/src/main.rs (replaced: channel limit never applied)

```rust
                            {
                                let mut channels = state.channels.write().await;
                                let entry = channels.entry(ch.clone()).or_insert_with(HashSet::new);
                                if !my_channels.contains(&ch)
                                    && channels.len() >= state.max_channels
                                    && !channels.contains_key(&ch)
                                {
                                    can_sub = false;
                                } else {
                                    entry.insert(conn_id);
                                    my_channels.insert(ch.clone());
                                }
                            }
```
