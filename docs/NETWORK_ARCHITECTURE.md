# BYTEFALL network architecture

```text
Host game process (simulation authority)
  ├─ local host player input
  ├─ UDP :5554 discovery broadcasts ──> clients
  ├─ UDP :5555 <── client input messages
  └─ UDP :5555 ──> authoritative snapshots to every client
```

The host binds gameplay UDP port 5555 on `0.0.0.0`, so packets can arrive through its Wi-Fi interface. Clients connect to the host's real IPv4 address, not to `0.0.0.0`. Discovery broadcasts a small BYTEFALL beacon on UDP 5554; manual IPv4 entry is the fallback when an access point filters broadcast traffic.

Clients transmit input intent: movement keys, mouse position, fire, reload, dash and ability state. The host owns player positions, walls, bullets, collision, damage, respawn, ability effects and scores. It advances the simulation and sends serialized JSON snapshots with increasing sequence numbers. A modified client cannot award itself health or points through the normal protocol.

UDP is connectionless and does not guarantee delivery or ordering. BYTEFALL sends current input and world snapshots repeatedly, so a later update supersedes a lost older update. This favors low latency on a small LAN; it is not intended for the public internet.

The host tracks the most recent packet from each endpoint and removes clients silent for 10 seconds. Clients display connection loss when authoritative snapshots stop. The host can play alone while up to three clients join the running arena.

Chat uses the same authoritative path. A client sends only message text; the host derives the sender from the UDP endpoint, normalizes and rate-limits the text, assigns an ordered message ID, and includes recent history in repeated state snapshots. This makes chat eventually visible even if an earlier UDP snapshot is lost.

Security boundary: this is a trusted-LAN classroom game. Messages are not encrypted or authenticated. Do not expose UDP 5555 through router port forwarding.
