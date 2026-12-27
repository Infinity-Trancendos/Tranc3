# Federated learning (`src/federated`)

Combines model updates computed by participants, so their data stays with them.
Standard library only. Owner: Think Tank.

```python
from src.federated import FederatedRound

round_ = FederatedRound(dimension=3)          # trimmed mean, 3 participants minimum
round_.submit("phone", [0.1, 0.0, -0.2])
round_.submit("laptop", [0.1, 0.1, -0.2])
round_.submit("server", [0.2, 0.0, -0.1])
result = round_.close()                       # result.delta, .participants, .rejected
```

| Mode | State |
|---|---|
| Offline (one device) | The library runs with no network. |
| Local online (your own network) | Not built: needs a transport and participant authentication. |
| Web | Not built. |

Not provided: secure aggregation (the coordinator sees each update), privacy-budget
accounting (no epsilon can be claimed), and participant authentication.
