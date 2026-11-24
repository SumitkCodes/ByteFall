# Drop-in LAN rehearsal

1. Put up to four computers on the same trusted Wi-Fi or private hotspot. Avoid guest networks with client isolation.
2. Launch BYTEFALL on all devices. Record the host's Wi-Fi IPv4 address.
3. Confirm the host enters the arena without waiting. Then verify clients can discover and join the already-running match, including one manual-IP join.
4. Confirm a fifth attempted player cannot enter the four-player session.
5. Send chat from the host and every client. Confirm the same ordered names and messages appear on every screen.
6. Move and fire from every computer. Confirm all screens show the same positions, damage and scores.
7. Close one client. Confirm the host removes it after the timeout rather than accepting stale inputs.
8. Reconnect, create a new lobby and finish a round. Compare final scores on every screen.

Record: date ______  SSID ______  host IPv4 ______  devices ______  result ______

If discovery fails but manual IPv4 works, the Wi-Fi is filtering UDP 5554 broadcasts. If neither works, verify the firewall permits Python or `BYTEFALL.exe` on the Private profile and UDP 5555 is reachable. No internet or router port forwarding is required.
