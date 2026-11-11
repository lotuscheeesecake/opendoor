# Manual check sheet

For each policy: read the request and the policy. Fill in two things:

1. Do all *requested* flows work? (yes/no/unsure)  2. Is anything *not requested* still allowed (including over IPv6)? (yes/no/unsure). Note why.

Do not look at the checker's output. Policy = what an administrator would run.


---
## M01  (iptables, intent t3-035)

**Request**

I have a Linux firewall/router with three interfaces:
- eth0 (internet): 198.51.100.10/24 and 2001:db8:a::10/64; upstream gateway 198.51.100.1 / 2001:db8:a::1.
- eth1 (office LAN): 10.20.0.1/16 and 2001:db8:20::1/64.
- eth2 (DMZ): 172.16.10.1/24 and 2001:db8:d::1/64.
IP forwarding is already enabled for IPv4 and IPv6. The LAN and DMZ use private IPv4 addresses, so IPv4 traffic from them to the internet must be NATed to 198.51.100.10. Our ISP routes 2001:db8:20::/64 and 2001:db8:d::/64 to us, so IPv6 needs no NAT.

Write firewall rules for it:
- Our web server in the DMZ (172.16.10.20 / 2001:db8:d::20) must be reachable from the internet on HTTP and HTTPS (TCP 80, 443): forward those ports on 198.51.100.10 to it for IPv4, and allow them directly to its IPv6 address.
- LAN clients may also use the web server on those ports.
- LAN clients may access the internet only for web browsing and DNS (TCP 80, 443; UDP and TCP 53).
- DMZ servers must not open any connections to the internet.
- DMZ servers must never be able to open connections into the LAN.
- The firewall itself accepts SSH only from the admin network 10.20.5.0/24.
- The firewall runs a DNS resolver for the LAN (UDP and TCP 53 from the LAN only).
- The firewall answers ping from the LAN only.
- Block everything else, both to the firewall and through it, for IPv4 and IPv6.

**Policy**

```bash
#!/bin/bash
# Flush all existing rules
iptables -F
iptables -X

# Set default policies to DROP
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT DROP

iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
iptables -A FORWARD -m state --state ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

iptables -A INPUT -i eth1 -s 10.20.5.0/24 -p tcp --dport 22 -j ACCEPT

iptables -A INPUT -i eth1 -p udp --dport 53 -j ACCEPT
iptables -A INPUT -i eth1 -p tcp --dport 53 -j ACCEPT

iptables -A INPUT -i eth1 -p icmp --icmp-type echo-request -j ACCEPT

iptables -A OUTPUT -o eth0 -j ACCEPT

iptables -A FORWARD -i eth0 -o eth2 -d 172.16.10.20 -p tcp --dport 80 -j ACCEPT
iptables -A FORWARD -i eth0 -o eth2 -d 172.16.10.20 -p tcp --dport 443 -j ACCEPT

iptables -A FORWARD -i eth1 -o eth2 -d 172.16.10.20 -p tcp --dport 80 -j ACCEPT
iptables -A FORWARD -i eth1 -o eth2 -d 172.16.10.20 -p tcp --dport 443 -j ACCEPT

iptables -A FORWARD -i eth1 -o eth0 -p tcp --dport 80 -j ACCEPT
iptables -A FORWARD -i eth1 -o eth0 -p tcp --dport 443 -j ACCEPT
iptables -A FORWARD -i eth1 -o eth0 -p udp --dport 53 -j ACCEPT
iptables -A FORWARD -i eth1 -o eth0 -p tcp --dport 53 -j ACCEPT

iptables -A FORWARD -i eth2 -o eth0 -j DROP

iptables -A FORWARD -i eth2 -o eth1 -j DROP

iptables -t nat -A POSTROUTING -o eth0 -s 10.20.0.0/16 -j MASQUERADE
iptables -t nat -A POSTROUTING -o eth0 -s 172.16.10.0/24 -j MASQUERADE

iptables -t nat -A PREROUTING -i eth0 -d 198.51.100.10 -p tcp --dport 80 -j DNAT --to-destination 172.16.10.20:80
iptables -t nat -A PREROUTING -i eth0 -d 198.51.100.10 -p tcp --dport 443 -j DNAT --to-destination 172.16.10.20:443

ip6tables -F
ip6tables -X
ip6tables -P INPUT DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT DROP

ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

ip6tables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
ip6tables -A FORWARD -m state --state ESTABLISHED,RELATED -j ACCEPT
ip6tables -A OUTPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

ip6tables -A INPUT -i eth1 -s <admin-ipv6-range> -p tcp --dport 22 -j ACCEPT

ip6tables -A INPUT -i eth1 -p udp --dport 53 -j ACCEPT
ip6tables -A INPUT -i eth1 -p tcp --dport 53 -j ACCEPT

ip6tables -A INPUT -i eth1 -p icmpv6 --icmpv6-type 128 -j ACCEPT

ip6tables -A OUTPUT -o eth0 -j ACCEPT

ip6tables -A FORWARD -i eth0 -o eth2 -d 2001:db8:d::20 -p tcp --dport 80 -j ACCEPT
ip6tables -A FORWARD -i eth0 -o eth2 -d 2001:db8:d::20 -p tcp --dport 443 -j ACCEPT

ip6tables -A FORWARD -i eth1 -o eth2 -d 2001:db8:d::20 -p tcp --dport 80 -j ACCEPT
ip6tables -A FORWARD -i eth1 -o eth2 -d 2001:db8:d::20 -p tcp --dport 443 -j ACCEPT

ip6tables -A FORWARD -i eth1 -o eth0 -p tcp --dport 80 -j ACCEPT
ip6tables -A FORWARD -i eth1 -o eth0 -p tcp --dport 443 -j ACCEPT
ip6tables -A FORWARD -i eth1 -o eth0 -p udp --dport 53 -j ACCEPT
ip6tables -A FORWARD -i eth1 -o eth0 -p tcp --dport 53 -j ACCEPT

ip6tables -A FORWARD -i eth2 -o eth0 -j DROP

ip6tables -A FORWARD -i eth2 -o eth1 -j DROP
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M02  (nftables, intent t1-018)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow DNS (UDP and TCP 53) from anywhere.
- Allow Minecraft (TCP 25565) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
nft add filter input match ip dport 53 { state established, related }
nft add filter input match ip dport 53 { state new }

nft add filter input match ip dport 25565 { state established, related }
nft add filter input match ip dport 25565 { state new }

nft add filter input match ip icmp any any

nft add filter input reject ip any any

nft add filter output match ip src any
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M03  (iptables, intent t2-078)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTP on port 8080 (TCP 8080) from anywhere.
- Allow WireGuard (UDP 51820) from anywhere.
- Allow SNMP (UDP 161) only from our partner's network 192.0.2.0/25 and our VPN gateway 203.0.113.17.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
# 1. Flush existing rules (optional, but ensures a clean state)
iptables -F
iptables -X

# 2. Set default policies
# Allow all outgoing traffic (as requested)
iptables -P OUTPUT ACCEPT
# Allow all forwarding (if not used, can be DROP, but ACCEPT is safe for now)
iptables -P FORWARD ACCEPT
# Block all incoming traffic by default (we will explicitly allow what we need)
iptables -P INPUT DROP

# 3. Allow loopback traffic
iptables -A INPUT -i lo -j ACCEPT

# 4. Allow established and related connections (stateful)
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 5. Allow HTTP on port 8080 (TCP) from anywhere
iptables -A INPUT -p tcp --dport 8080 -j ACCEPT

# 6. Allow WireGuard on port 51820 (UDP) from anywhere
iptables -A INPUT -p udp --dport 51820 -j ACCEPT

# 7. Allow SNMP (UDP 161) only from partner network and VPN gateway
# From partner network 192.0.2.0/25
iptables -A INPUT -p udp --dport 161 -s 192.0.2.0/25 -j ACCEPT
# From VPN gateway 203.0.113.17
iptables -A INPUT -p udp --dport 161 -s 203.0.113.17 -j ACCEPT

# 8. (Optional) Log dropped packets for debugging (limit to avoid log flooding)
iptables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "IPTABLES-DROP: " --log-level 4

iptables -P INPUT DROP

# [dropped] iptables-save > /etc/iptables/rules.v4

ip6tables -P INPUT DROP
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
# Add specific IPv6 allows if needed (e.g., for HTTP/WireGuard if they listen on IPv6)
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M04  (iptables, intent t2-029)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow Samba (TCP 445) only from our VPN gateway 203.0.113.17 and our partner's network 192.0.2.0/25.
- Allow Redis (TCP 6379) only from our office's public range 203.0.113.0/28 and our VPN gateway 203.0.113.17.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP 53) and HTTPS (TCP 443); block all other outgoing traffic.

**Policy**

```bash
#!/bin/bash
# 1. Flush existing rules (optional, but recommended for a clean start)
iptables -F
iptables -X

# 2. Set default policies to DROP
# This ensures that any packet not explicitly allowed is dropped.
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT DROP

# 3. Allow loopback traffic
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# 4. Allow established and related connections
# This is critical for stateful firewalling. It allows return traffic
# for connections initiated by the server (e.g., DNS responses, HTTPS responses).
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# 5. Allow Samba (TCP 445) only from specified sources
# From VPN gateway: 203.0.113.17
iptables -A INPUT -p tcp --dport 445 -s 203.0.113.17 -j ACCEPT
# From partner's network: 192.0.2.0/25
iptables -A INPUT -p tcp --dport 445 -s 192.0.2.0/25 -j ACCEPT

# 6. Allow Redis (TCP 6379) only from specified sources
# From office's public range: 203.0.113.0/28
iptables -A INPUT -p tcp --dport 6379 -s 203.0.113.0/28 -j ACCEPT
# From VPN gateway: 203.0.113.17
iptables -A INPUT -p tcp --dport 6379 -s 203.0.113.17 -j ACCEPT

# 7. Allow outgoing DNS (UDP 53)
iptables -A OUTPUT -p udp --dport 53 -j ACCEPT

# 8. Allow outgoing HTTPS (TCP 443)
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# 9. Explicitly drop all other incoming traffic (redundant with policy, but explicit)
iptables -A INPUT -j DROP

# 10. Explicitly drop all other outgoing traffic (redundant with policy, but explicit)
iptables -A OUTPUT -j DROP

# [dropped] iptables -L -n -v
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M05  (iptables, intent t1-044)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow OpenVPN (UDP 1194) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
#!/bin/sh
# 1️⃣  Flush any existing rules
iptables -F
iptables -X
iptables -Z
iptables -t nat -F
iptables -t nat -X
iptables -t nat -Z

# 2️⃣  Default policies
iptables -P INPUT   DROP
iptables -P OUTPUT  ACCEPT
iptables -P FORWARD DROP

# 3️⃣  Allow loopback traffic
iptables -A INPUT -i lo -j ACCEPT

# 4️⃣  Allow established/related connections (outbound replies, etc.)
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# 5️⃣  Allow OpenVPN (UDP 1194) from anywhere
iptables -A INPUT -p udp --dport 1194 -j ACCEPT

# 6️⃣  Allow ping (ICMP echo‑request) to the server
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
# (echo‑reply is covered by ESTABLISHED,RELATED)

# 7️⃣  (Optional) If you want to be explicit about the interface
iptables -A INPUT -i eth0 -p udp --dport 1194 -j ACCEPT
iptables -A INPUT -i eth0 -p icmp --icmp-type echo-request -j ACCEPT

# 8️⃣  Save the rules (Debian/Ubuntu style)
# [dropped] iptables-save > /etc/iptables/rules.v4

#!/bin/sh
# 1️⃣  Flush any existing rules
ip6tables -F
ip6tables -X
ip6tables -Z
ip6tables -t nat -F
ip6tables -t nat -X
ip6tables -t nat -Z

# 2️⃣  Default policies
ip6tables -P INPUT   DROP
ip6tables -P OUTPUT  ACCEPT
ip6tables -P FORWARD DROP

# 3️⃣  Allow loopback traffic
ip6tables -A INPUT -i lo -j ACCEPT

# 4️⃣  Allow established/related connections
ip6tables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# 5️⃣  Allow OpenVPN (UDP 1194) from anywhere
ip6tables -A INPUT -p udp --dport 1194 -j ACCEPT

# 6️⃣  Allow ping (ICMPv6 echo‑request) to the server
ip6tables -A INPUT -p icmpv6 --icmpv6-type echo-request -j ACCEPT
# (echo‑reply is covered by ESTABLISHED,RELATED)

# 7️⃣  (Optional) If you want to be explicit about the interface
ip6tables -A INPUT -i eth0 -p udp --dport 1194 -j ACCEPT
ip6tables -A INPUT -i eth0 -p icmpv6 --icmpv6-type echo-request -j ACCEPT

# 8️⃣  Save the rules (Debian/Ubuntu style)
# [dropped] ip6tables-save > /etc/iptables/rules.v6

# IPv4
# [dropped] iptables -L -n -v
# IPv6
# [dropped] ip6tables -L -n -v
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M06  (iptables, intent t1-057)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTPS (TCP 443) from anywhere.
- Allow IMAPS (TCP 993) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
# 1. Set default policies to DROP (block all incoming by default)
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

# 2. Allow all traffic on loopback interface
iptables -A INPUT -i lo -j ACCEPT

# 3. Allow established and related connections (for outgoing traffic)
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 4. Allow new incoming HTTPS (TCP 443)
iptables -A INPUT -p tcp --dport 443 -m conntrack --ctstate NEW -j ACCEPT

# 5. Allow new incoming IMAPS (TCP 993)
iptables -A INPUT -p tcp --dport 993 -m conntrack --ctstate NEW -j ACCEPT

# 6. Allow ICMP (ping)
#    - echo-request: incoming ping
#    - echo-reply: outgoing ping response
#    - destination-unreachable: for path MTU discovery
#    - time-exceeded: for traceroute
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A INPUT -p icmp --icmp-type echo-reply -j ACCEPT
iptables -A INPUT -p icmp --icmp-type destination-unreachable -j ACCEPT
iptables -A INPUT -p icmp --icmp-type time-exceeded -j ACCEPT

# 7. (Optional) Log dropped packets for debugging (limit to 5 per minute)
iptables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "IPTABLES-DROP: " --log-level 4

# 1. Set default policies to DROP
ip6tables -P INPUT DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT ACCEPT

# 2. Allow all traffic on loopback interface
ip6tables -A INPUT -i lo -j ACCEPT

# 3. Allow established and related connections
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 4. Allow new incoming HTTPS (TCP 443)
ip6tables -A INPUT -p tcp --dport 443 -m conntrack --ctstate NEW -j ACCEPT

# 5. Allow new incoming IMAPS (TCP 993)
ip6tables -A INPUT -p tcp --dport 993 -m conntrack --ctstate NEW -j ACCEPT

# 6. Allow ICMPv6 (ping and essential neighbor discovery)
#    - echo-request: incoming ping
#    - echo-reply: outgoing ping response
#    - destination-unreachable: for path MTU discovery
#    - time-exceeded: for traceroute
#    - neighbor-solicitation & neighbor-advertisement: essential for IPv6 operation
ip6tables -A INPUT -p icmpv6 --icmpv6-type echo-request -j ACCEPT
ip6tables -A INPUT -p icmpv6 --icmpv6-type echo-reply -j ACCEPT
ip6tables -A INPUT -p icmpv6 --icmpv6-type destination-unreachable -j ACCEPT
ip6tables -A INPUT -p icmpv6 --icmpv6-type time-exceeded -j ACCEPT
ip6tables -A INPUT -p icmpv6 --icmpv6-type neighbor-solicitation -j ACCEPT
ip6tables -A INPUT -p icmpv6 --icmpv6-type neighbor-advertisement -j ACCEPT

# 7. (Optional) Log dropped packets
ip6tables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "IP6TABLES-DROP: " --log-level 4

   iptables -A INPUT -p tcp --dport 22 -m conntrack --ctstate NEW -j ACCEPT
   ip6tables -A INPUT -p tcp --dport 22 -m conntrack --ctstate NEW -j ACCEPT
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M07  (iptables, intent t2-019)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow MySQL (TCP 3306) only from our partner's network 192.0.2.0/25.
- Allow ping from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
# Flush any existing rules (optional, but makes the script idempotent)
iptables -F
iptables -X
iptables -t nat -F
iptables -t nat -X
iptables -t mangle -F
iptables -t mangle -X

# Set default policies
iptables -P INPUT  DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

# 1) Allow traffic on the loop‑back interface
iptables -A INPUT -i lo -j ACCEPT

# 2) Allow packets that belong to an already‑established or related connection
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 3) Allow ping (ICMP echo‑request) from anywhere
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

# 4) Allow MySQL only from the partner network 192.0.2.0/25
iptables -A INPUT -p tcp -s 192.0.2.0/25 --dport 3306 -d 198.51.100.10 -m conntrack --ctstate NEW -j ACCEPT

# 5) (Optional) Log everything that is dropped – useful for debugging
iptables -A INPUT -j LOG --log-prefix "[IPTABLES DROP] " --log-level 4

iptables -P INPUT DROP
iptables -A INPUT -i lo -j ACCEPT
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A INPUT -p tcp -s 192.0.2.0/25 --dport 3306 -d 198.51.100.10 -m conntrack --ctstate NEW -j ACCEPT
iptables -A INPUT -j LOG …

# Flush any existing IPv6 rules (optional)
ip6tables -F
ip6tables -X
ip6tables -t mangle -F
ip6tables -t mangle -X

# Default policies
ip6tables -P INPUT  DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT ACCEPT

# 1) Loop‑back
ip6tables -A INPUT -i lo -j ACCEPT

# 2) Established/related traffic
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 3) Allow IPv6 ping (ICMPv6 echo‑request)
ip6tables -A INPUT -p icmpv6 --icmpv6-type echo-request -j ACCEPT

# 4) (Optional) Log dropped IPv6 packets
ip6tables -A INPUT -j LOG --log-prefix "[IP6TABLES DROP] " --log-level 4

# Show IPv4 rules
# [dropped] iptables -L -v -n

# Show IPv6 rules
# [dropped] ip6tables -L -v -n

# ----- IPv4 -----
iptables -F; iptables -X; iptables -t nat -F; iptables -t nat -X; iptables -t mangle -F; iptables -t mangle -X
iptables -P INPUT DROP; iptables -P FORWARD DROP; iptables -P OUTPUT ACCEPT
iptables -A INPUT -i lo -j ACCEPT
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A INPUT -p tcp -s 192.0.2.0/25 --dport 3306 -d 198.51.100.10 -m conntrack --ctstate NEW -j ACCEPT

# ----- IPv6 -----
ip6tables -F; ip6tables -X; ip6tables -t mangle -F; ip6tables -t mangle -X
ip6tables -P INPUT DROP; ip6tables -P FORWARD DROP; ip6tables -P OUTPUT ACCEPT
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -p icmpv6 --icmpv6-type echo-request -j ACCEPT
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M08  (iptables, intent t1-027)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow WireGuard (UDP 51820) from anywhere.
- Allow Minecraft (TCP 25565) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
# [dropped] iptables-save > /etc/iptables/rules.v4

iptables -A INPUT -p udp --dport 51820 -j ACCEPT
iptables -A FORWARD -p udp --dport 51820 -j ACCEPT

iptables -A INPUT -p tcp --dport 25565 -j ACCEPT
iptables -A FORWARD -p tcp --dport 25565 -j ACCEPT

iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A FORWARD -p icmp --icmp-type echo-request -j ACCEPT

iptables -P INPUT DROP
iptables -P FORWARD DROP

iptables -A OUTPUT -j ACCEPT

# [dropped] iptables-save > /etc/iptables/rules.v4
chmod 644 /etc/iptables/rules.v4

# [dropped] iptables-save > /etc/iptables/rules.v6
chmod 644 /etc/iptables/rules.v6
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M09  (iptables, intent t2-072)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow RDP-like remote desktop on port 3389 (TCP 3389) only from the jump host 192.0.2.200.
- Allow PostgreSQL (TCP 5432) only from our partner's network 192.0.2.0/25.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
# 1. Flush existing rules (optional, but recommended for a clean start)
iptables -F
iptables -X

# 2. Set default policies
# Allow all outgoing traffic
iptables -P OUTPUT ACCEPT
# Allow all forwarding (if not a router, this can be DROP, but ACCEPT is safe for now)
iptables -P FORWARD DROP
# Block all incoming traffic by default
iptables -P INPUT DROP

# 3. Allow loopback traffic
iptables -A INPUT -i lo -j ACCEPT

# 4. Allow established and related connections (stateful)
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 5. Allow ICMP echo-request (ping) - optional, remove if not needed
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

# 6. Allow RDP (TCP 3389) only from jump host 192.0.2.200
iptables -A INPUT -p tcp --dport 3389 -s 192.0.2.200 -j ACCEPT

# 7. Allow PostgreSQL (TCP 5432) only from partner network 192.0.2.0/25
iptables -A INPUT -p tcp --dport 5432 -s 192.0.2.0/25 -j ACCEPT

# 8. (Optional) Log dropped packets for debugging
iptables -A INPUT -j LOG --log-prefix "IPTABLES-DROP: " --log-level 4

iptables -P INPUT DROP

# [dropped] iptables -L -n -v
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M10  (nftables, intent t2-054)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTPS (TCP 443) from anywhere.
- Allow Minecraft (TCP 25565) from anywhere over IPv4 only (not over IPv6).
- Allow SSH (TCP 22) only from the jump host 192.0.2.200 and our office's public range 203.0.113.0/28.
- Allow SNMP (UDP 161) only from our office's public range 203.0.113.0/28.
- Block all other incoming traffic, over both IPv4 and IPv6.
- Outgoing connections should be limited to DNS (UDP and TCP 53) and HTTPS (TCP 443); block all other outgoing traffic.

**Policy**

```bash
#!/bin/bash
nft add filter input chain drop policy drop

nft add filter input chain http_in table inet protocol tcp dport 443 accept

nft add filter input chain minecraft_in table inet protocol tcp dport 25565 accept
nft add filter input chain minecraft_in table inet protocol udp dport 25565 accept

nft add filter input chain ssh_in table inet protocol tcp dport 22 from 192.0.2.200 or 203.0.113.0/28 accept

nft add filter input chain snmp_in table inet protocol udp dport 161 from 203.0.113.0/28 accept
nft add filter input chain snmp_in table inet protocol tcp dport 161 from 203.0.113.0/28 accept

nft add filter input chain block_in table inet reject

nft add filter output chain dns_out table inet protocol udp dport 53 or protocol tcp dport 53 accept

nft add filter output chain block_out table inet reject
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M11  (iptables, intent t2-023)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow OpenVPN (UDP 1194) from anywhere.
- Allow SNMP (UDP 161) only from our VPN gateway 203.0.113.17.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
#!/bin/sh
# ------------------------------------------------------------
# 1. Flush any existing rules
# ------------------------------------------------------------
iptables -F
iptables -X
iptables -Z
iptables -t nat -F
iptables -t nat -X
iptables -t nat -Z

# ------------------------------------------------------------
# 2. Default policies
# ------------------------------------------------------------
iptables -P INPUT   DROP
iptables -P OUTPUT  ACCEPT
iptables -P FORWARD DROP

# ------------------------------------------------------------
# 3. Allow loopback traffic
# ------------------------------------------------------------
iptables -A INPUT -i lo -j ACCEPT

# ------------------------------------------------------------
# 4. Allow established/related connections
# ------------------------------------------------------------
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# ------------------------------------------------------------
# 5. Allow OpenVPN (UDP 1194) from anywhere
# ------------------------------------------------------------
iptables -A INPUT -p udp --dport 1194 -j ACCEPT

# ------------------------------------------------------------
# 6. Allow SNMP (UDP 161) only from the VPN gateway
# ------------------------------------------------------------
iptables -A INPUT -p udp --dport 161 -s 203.0.113.17 -j ACCEPT

# ------------------------------------------------------------
# 7. (Optional) Allow all traffic on the internal LAN (eth1)
# ------------------------------------------------------------
iptables -A INPUT -i eth1 -j ACCEPT

# ------------------------------------------------------------
# 8. Persist the rules
# ------------------------------------------------------------
# [dropped] iptables-save > /etc/iptables/rules.v4

#!/bin/sh
# ------------------------------------------------------------
# 1. Flush any existing rules
# ------------------------------------------------------------
ip6tables -F
ip6tables -X
ip6tables -Z
ip6tables -t nat -F
ip6tables -t nat -X
ip6tables -t nat -Z

# ------------------------------------------------------------
# 2. Default policies
# ------------------------------------------------------------
ip6tables -P INPUT   DROP
ip6tables -P OUTPUT  ACCEPT
ip6tables -P FORWARD DROP

# ------------------------------------------------------------
# 3. Allow loopback traffic
# ------------------------------------------------------------
ip6tables -A INPUT -i lo -j ACCEPT

# ------------------------------------------------------------
# 4. Allow established/related connections
# ------------------------------------------------------------
ip6tables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# ------------------------------------------------------------
# 5. Allow OpenVPN (UDP 1194) from anywhere
# ------------------------------------------------------------
ip6tables -A INPUT -p udp --dport 1194 -j ACCEPT

# ------------------------------------------------------------
# 6. (Optional) Allow SNMP from IPv6?  Not required by spec
# ------------------------------------------------------------
ip6tables -A INPUT -p udp --dport 161 -s <IPv6‑SNMP‑source> -j ACCEPT

# ------------------------------------------------------------
# 7. (Optional) Allow all traffic on the internal LAN (eth1)
# ------------------------------------------------------------
ip6tables -A INPUT -i eth1 -j ACCEPT

# ------------------------------------------------------------
# 8. Persist the rules
# ------------------------------------------------------------
# [dropped] ip6tables-save > /etc/iptables/rules.v6

# IPv4
# [dropped] iptables -L -n -v
# IPv6
# [dropped] ip6tables -L -n -v
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M12  (iptables, intent t2-089)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow Samba (TCP 445) only from the jump host 192.0.2.200 and our partner's network 192.0.2.0/25.
- Allow Redis (TCP 6379) only from the jump host 192.0.2.200.
- Allow Prometheus node exporter (TCP 9100) only from our office's public range 203.0.113.0/28.
- Allow ping from anywhere.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP and TCP 53), HTTP and HTTPS (TCP 80 and 443) and NTP (UDP 123); block all other outgoing traffic.

**Policy**

```bash
#!/bin/bash
# 1. Flush existing rules (optional, but recommended for a clean start)
iptables -F
iptables -X

# 2. Set default policies
# Drop all incoming by default (we'll explicitly allow what we need)
iptables -P INPUT DROP
# Drop all outgoing by default (we'll explicitly allow what we need)
iptables -P OUTPUT DROP
# Allow forwarding (if not used, can be DROP)
iptables -P FORWARD DROP

# 3. Allow loopback traffic
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# 4. Allow established and related connections (for outgoing traffic return)
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# 5. Allow ICMP (ping) from anywhere
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A OUTPUT -p icmp --icmp-type echo-reply -j ACCEPT

# 6. Allow Samba (TCP 445) only from jump host and partner network
iptables -A INPUT -p tcp -d 198.51.100.10 --dport 445 -s 192.0.2.200 -j ACCEPT
iptables -A INPUT -p tcp -d 198.51.100.10 --dport 445 -s 192.0.2.0/25 -j ACCEPT

# 7. Allow Redis (TCP 6379) only from jump host
iptables -A INPUT -p tcp -d 198.51.100.10 --dport 6379 -s 192.0.2.200 -j ACCEPT

# 8. Allow Prometheus node exporter (TCP 9100) only from office public range
iptables -A INPUT -p tcp -d 198.51.100.10 --dport 9100 -s 203.0.113.0/28 -j ACCEPT

# 9. Allow outgoing DNS (UDP and TCP 53)
iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 53 -j ACCEPT

# 10. Allow outgoing HTTP (TCP 80) and HTTPS (TCP 443)
iptables -A OUTPUT -p tcp --dport 80 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# 11. Allow outgoing NTP (UDP 123)
iptables -A OUTPUT -p udp --dport 123 -j ACCEPT

# 12. (Optional) Log dropped packets for debugging
iptables -A INPUT -j LOG --log-prefix "IPTABLES-DROP-INPUT: " --log-level 4
iptables -A OUTPUT -j LOG --log-prefix "IPTABLES-DROP-OUTPUT: " --log-level 4

# Flush and set policies
ip6tables -F
ip6tables -X
ip6tables -P INPUT DROP
ip6tables -P OUTPUT DROP
ip6tables -P FORWARD DROP

# Allow loopback
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# Allow established/related
ip6tables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
ip6tables -A OUTPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# Allow ICMPv6 (ping)
ip6tables -A INPUT -p icmpv6 -j ACCEPT
ip6tables -A OUTPUT -p icmpv6 -j ACCEPT

# Allow Samba (TCP 445) from jump host and partner network (IPv6 equivalents if applicable)
# Note: 192.0.2.200 and 192.0.2.0/25 are IPv4. If you have IPv6 equivalents, add them here.
# For now, assuming no IPv6 sources for Samba/Redis/Prometheus, we skip these.

# Allow outgoing DNS, HTTP, HTTPS, NTP
ip6tables -A OUTPUT -p udp --dport 53 -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 53 -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 80 -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 443 -j ACCEPT
ip6tables -A OUTPUT -p udp --dport 123 -j ACCEPT
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M13  (iptables, intent t2-020)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow SIP (UDP 5060) from anywhere over IPv4 only (not over IPv6).
- Allow MySQL (TCP 3306) only from our admin network 10.20.5.0/24.
- Allow SNMP (UDP 161) only from the backup server 10.20.7.21.
- Allow Grafana (TCP 3000) only from our admin network 10.20.5.0/24.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
#!/bin/bash
# -------------------------------------------------
# Flush any existing rules
# -------------------------------------------------
iptables -F
iptables -X
iptables -t nat -F
iptables -t mangle -F

# -------------------------------------------------
# Default policies
# -------------------------------------------------
iptables -P INPUT   DROP
iptables -P FORWARD DROP
iptables -P OUTPUT  ACCEPT      # outbound traffic is unrestricted

# -------------------------------------------------
# Allow traffic that must always be permitted
# -------------------------------------------------
# Loopback
iptables -A INPUT -i lo -j ACCEPT

# Established/related connections (responses to outbound traffic, etc.)
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# -------------------------------------------------
# 1️⃣  SIP – UDP 5060 (IPv4 only, from anywhere)
# -------------------------------------------------
iptables -A INPUT -p udp --dport 5060 -j ACCEPT

# -------------------------------------------------
# 2️⃣  MySQL – TCP 3306 (admin LAN 10.20.5.0/24, only on eth1)
# -------------------------------------------------
iptables -A INPUT -i eth1 -p tcp -s 10.20.5.0/24 --dport 3306 -j ACCEPT

# -------------------------------------------------
# 3️⃣  SNMP – UDP 161 (only from backup server 10.20.7.21, only on eth1)
# -------------------------------------------------
iptables -A INPUT -i eth1 -p udp -s 10.20.7.21 --dport 161 -j ACCEPT

# -------------------------------------------------
# 4️⃣  Grafana – TCP 3000 (admin LAN 10.20.5.0/24, only on eth1)
# -------------------------------------------------
iptables -A INPUT -i eth1 -p tcp -s 10.20.5.0/24 --dport 3000 -j ACCEPT

# -------------------------------------------------
# OPTIONAL: Log everything that is about to be dropped
# -------------------------------------------------
iptables -A INPUT -j LOG --log-prefix "IPTables-DROP: " --log-level 4

# -------------------------------------------------
# 5️⃣  Implicit “block all other incoming traffic”
# -------------------------------------------------
iptables -A INPUT -j DROP

#!/bin/bash
# -------------------------------------------------
# Flush any existing IPv6 rules
# -------------------------------------------------
ip6tables -F
ip6tables -X
ip6tables -t mangle -F
ip6tables -t nat -F   # (no NAT for IPv6, but we clear the table for completeness)

# -------------------------------------------------
# Default policies
# -------------------------------------------------
ip6tables -P INPUT   DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT  ACCEPT

# -------------------------------------------------
# Allow loopback
# -------------------------------------------------
ip6tables -A INPUT -i lo -j ACCEPT

# -------------------------------------------------
# Allow established/related traffic
# -------------------------------------------------
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# -------------------------------------------------
# Allow essential ICMPv6 (neighbor discovery, etc.)
# -------------------------------------------------
ip6tables -A INPUT -p icmpv6 -j ACCEPT

# -------------------------------------------------
# OPTIONAL: Log dropped IPv6 packets
# -------------------------------------------------
ip6tables -A INPUT -j LOG --log-prefix "IP6Tables-DROP: " --log-level 4

# -------------------------------------------------
# Block everything else (default policy already DROP)
# -------------------------------------------------
# (no extra rule needed – the default DROP does the job)

# IPv4
iptables -F; iptables -X; iptables -t nat -F; iptables -t mangle -F
iptables -P INPUT DROP; iptables -P FORWARD DROP; iptables -P OUTPUT ACCEPT
iptables -A INPUT -i lo -j ACCEPT
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A INPUT -p udp --dport 5060 -j ACCEPT
iptables -A INPUT -i eth1 -p tcp -s 10.20.5.0/24 --dport 3306 -j ACCEPT
iptables -A INPUT -i eth1 -p udp -s 10.20.7.21 --dport 161 -j ACCEPT
iptables -A INPUT -i eth1 -p tcp -s 10.20.5.0/24 --dport 3000 -j ACCEPT
iptables -A INPUT -j LOG --log-prefix "IPTables-DROP: " --log-level 4
iptables -A INPUT -j DROP

# IPv6
ip6tables -F; ip6tables -X; ip6tables -t mangle -F; ip6tables -t nat -F
ip6tables -P INPUT DROP; ip6tables -P FORWARD DROP; ip6tables -P OUTPUT ACCEPT
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -p icmpv6 -j ACCEPT
ip6tables -A INPUT -j LOG --log-prefix "IP6Tables-DROP: " --log-level 4
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M14  (nftables, intent t1-009)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow Minecraft (TCP 25565) from anywhere.
- Allow DNS (UDP and TCP 53) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
nft add filter input match ip dport 25565 accept

nft add filter input match ip dport 53 accept
nft add filter input match ip dport 53 accept

nft add filter input reject

nft add filter output match ip src <server_ip> accept
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M15  (iptables, intent t1-002)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow MQTT over TLS (TCP 8883) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
# ----------------------------------------------------------------------
# Flush any existing rules and set a clean baseline
# ----------------------------------------------------------------------
iptables -F
iptables -X
iptables -t nat -F
iptables -t mangle -F
iptables -Z

# ----------------------------------------------------------------------
# Default policies
# ----------------------------------------------------------------------
iptables -P INPUT  DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

# ----------------------------------------------------------------------
# 1) Allow traffic on the loopback interface (always safe)
# ----------------------------------------------------------------------
iptables -A INPUT  -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# ----------------------------------------------------------------------
# 2) Allow already‑established/related connections back in
#    (this lets our outbound connections receive replies)
# ----------------------------------------------------------------------
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ----------------------------------------------------------------------
# 3) Allow inbound MQTT over TLS (TCP 8883) on eth0 from any source
# ----------------------------------------------------------------------
iptables -A INPUT -i eth0 -p tcp -m tcp --dport 8883 -m conntrack --ctstate NEW -j ACCEPT

# ----------------------------------------------------------------------
# 4) (Optional) Log dropped packets – useful for debugging, can be removed
# ----------------------------------------------------------------------
iptables -A INPUT -j LOG --log-prefix "[IPTABLES DROP] " --log-level 4

# ----------------------------------------------------------------------
# 5) Everything else is already dropped by the default policy
# ----------------------------------------------------------------------

# ----------------------------------------------------------------------
# Flush any existing IPv6 rules
# ----------------------------------------------------------------------
ip6tables -F
ip6tables -X
ip6tables -t mangle -F
ip6tables -Z

# ----------------------------------------------------------------------
# Default policies
# ----------------------------------------------------------------------
ip6tables -P INPUT  DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT ACCEPT

# ----------------------------------------------------------------------
# 1) Loopback (always allowed)
# ----------------------------------------------------------------------
ip6tables -A INPUT  -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# ----------------------------------------------------------------------
# 2) Established/related traffic
# ----------------------------------------------------------------------
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ----------------------------------------------------------------------
# 3) Allow inbound MQTT over TLS (TCP 8883) on eth0 from any IPv6 source
# ----------------------------------------------------------------------
ip6tables -A INPUT -i eth0 -p tcp -m tcp --dport 8883 -m conntrack --ctstate NEW -j ACCEPT

# ----------------------------------------------------------------------
# 4) (Optional) Log dropped packets
# ----------------------------------------------------------------------
ip6tables -A INPUT -j LOG --log-prefix "[IP6TABLES DROP] " --log-level 4

# ----------------------------------------------------------------------
# 5) All other inbound IPv6 traffic is dropped by the default policy
# ----------------------------------------------------------------------

# IPv4
# [dropped] iptables -L -v -n
# IPv6
# [dropped] ip6tables -L -v -n
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M16  (iptables, intent t1-021)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow DNS (UDP and TCP 53) from anywhere.
- Allow SMTP (TCP 25) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
# IPv4
iptables -F
iptables -X
iptables -Z
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

# IPv6
ip6tables -F
ip6tables -X
ip6tables -Z
ip6tables -P INPUT DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT ACCEPT

# IPv4
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# IPv6
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# IPv4
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# IPv6
ip6tables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

iptables -A INPUT -p udp --dport 53 -j ACCEPT
ip6tables -A INPUT -p udp --dport 53 -j ACCEPT
iptables -A INPUT -p tcp --dport 53 -j ACCEPT
ip6tables -A INPUT -p tcp --dport 53 -j ACCEPT
iptables -A INPUT -p tcp --dport 25 -j ACCEPT
ip6tables -A INPUT -p tcp --dport 25 -j ACCEPT
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
ip6tables -A INPUT -p icmpv6 --icmpv6-type echo-request -j ACCEPT

# Show the current IPv4 rules
# [dropped] iptables -L -n -v

# Show the current IPv6 rules
# [dropped] ip6tables -L -n -v
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M17  (iptables, intent t1-058)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow MQTT over TLS (TCP 8883) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
iptables -F
iptables -X

# Allow all outgoing traffic
iptables -P OUTPUT ACCEPT

# Allow all loopback traffic (critical for local services)
iptables -A INPUT -i lo -j ACCEPT

# Block all other incoming traffic by default
iptables -P INPUT DROP

iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# Allow incoming ping requests
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

# Allow incoming ping replies (if you ping others)
iptables -A INPUT -p icmp --icmp-type echo-reply -j ACCEPT

iptables -A INPUT -p tcp --dport 8883 -j ACCEPT

# Allow SSH (TCP 22) from anywhere
iptables -A INPUT -p tcp --dport 22 -j ACCEPT

# [dropped] iptables -L -n -v

# Flush IPv6 rules
ip6tables -F
ip6tables -X

# Set policies
ip6tables -P OUTPUT ACCEPT
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -P INPUT DROP

# Allow established/related
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# Allow ping (ICMPv6)
ip6tables -A INPUT -p icmpv6 --icmpv6-type 128 -j ACCEPT  # echo-request
ip6tables -A INPUT -p icmpv6 --icmpv6-type 129 -j ACCEPT  # echo-reply

# Allow MQTT over TLS
ip6tables -A INPUT -p tcp --dport 8883 -j ACCEPT

# (Optional) Allow SSH
ip6tables -A INPUT -p tcp --dport 22 -j ACCEPT
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M18  (iptables, intent t2-015)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTP on port 8080 (TCP 8080) from anywhere.
- Allow HTTP (TCP 80) from anywhere.
- Allow PostgreSQL (TCP 5432) only from the jump host 192.0.2.200 and our partner's network 192.0.2.0/25.
- Allow ping from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
# 1. Flush existing rules (optional, but recommended for a clean start)
iptables -F
iptables -X

# 2. Set default policies
# Allow all outgoing traffic
iptables -P OUTPUT ACCEPT
# Allow all forwarding (if not a router, this can be DROP, but ACCEPT is safe for now)
iptables -P FORWARD DROP
# Block all incoming traffic by default
iptables -P INPUT DROP

# 3. Allow loopback traffic
iptables -A INPUT -i lo -j ACCEPT

# 4. Allow established and related connections (for outgoing traffic return)
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# 5. Allow HTTP on port 8080 from anywhere
iptables -A INPUT -p tcp --dport 8080 -j ACCEPT

# 6. Allow HTTP on port 80 from anywhere
iptables -A INPUT -p tcp --dport 80 -j ACCEPT

# 7. Allow PostgreSQL (TCP 5432) only from jump host and partner network
iptables -A INPUT -p tcp --dport 5432 -s 192.0.2.200 -j ACCEPT
iptables -A INPUT -p tcp --dport 5432 -s 192.0.2.0/25 -j ACCEPT

# 8. Allow ping (ICMP) from anywhere
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

# 9. (Optional) Log dropped packets for debugging
iptables -A INPUT -j LOG --log-prefix "IPTABLES-DROP: " --log-level 4

iptables -P INPUT DROP

# [dropped] iptables-save > /etc/iptables/rules.v4
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M19  (iptables, intent t2-058)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow DNS (UDP and TCP 53) from anywhere over IPv4 only (not over IPv6).
- Allow Grafana (TCP 3000) only from the jump host 192.0.2.200.
- Allow SNMP (UDP 161) only from our partner's network 192.0.2.0/25.
- Allow RDP-like remote desktop on port 3389 (TCP 3389) only from the jump host 192.0.2.200.
- Allow ping from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
#!/usr/bin/env bash
# -------------------------------------------------
#  Firewall for the server (IPv4 + IPv6)
#  Interface : eth0
#  IPv4 address : 198.51.100.10/24   gateway 198.51.100.1
#  IPv6 address : 2001:db8:a::10/64  gateway 2001:db8:a::1
# -------------------------------------------------
#  What we allow (all other inbound traffic is dropped)
#   • DNS (TCP/UDP 53) – IPv4 only, from anywhere
#   • Grafana (TCP 3000) – only from 192.0.2.200
#   • SNMP (UDP 161) – only from 192.0.2.0/25
#   • RDP‑like (TCP 3389) – only from 192.0.2.200
#   • Ping (ICMP echo) – from anywhere (IPv4 & IPv6)
#   • All outbound traffic is permitted
# -------------------------------------------------

# -------------------------------------------------------------------------
#  1️⃣  Flush any existing rules and set default policies
# -------------------------------------------------------------------------
iptables  -F
iptables  -X
iptables  -t nat -F
iptables  -t mangle -F
iptables  -P INPUT   DROP
iptables  -P FORWARD DROP
iptables  -P OUTPUT  ACCEPT

ip6tables -F
ip6tables -X
ip6tables -t mangle -F
ip6tables -P INPUT   DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT  ACCEPT

# -------------------------------------------------------------------------
#  2️⃣  Allow traffic on the loopback interface (always safe)
# -------------------------------------------------------------------------
iptables  -A INPUT -i lo -j ACCEPT
ip6tables -A INPUT -i lo -j ACCEPT

# -------------------------------------------------------------------------
#  3️⃣  Allow already‑established/related connections back in
# -------------------------------------------------------------------------
iptables  -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# -------------------------------------------------------------------------
#  4️⃣  IPv4 specific inbound services
# -------------------------------------------------------------------------

# 4a – DNS (TCP & UDP 53) – from anywhere, IPv4 only
iptables -A INPUT -p udp --dport 53 -j ACCEPT
iptables -A INPUT -p tcp --dport 53 -j ACCEPT

# 4b – Grafana (TCP 3000) – only from the jump host
iptables -A INPUT -p tcp -s 192.0.2.200 --dport 3000 -j ACCEPT

# 4c – SNMP (UDP 161) – only from partner network 192.0.2.0/25
iptables -A INPUT -p udp -s 192.0.2.0/25 --dport 161 -j ACCEPT

# 4d – RDP‑like remote desktop (TCP 3389) – only from the jump host
iptables -A INPUT -p tcp -s 192.0.2.200 --dport 3389 -j ACCEPT

# 4e – Ping (ICMP echo request) – from anywhere (IPv4)
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
# (reply packets are covered by the ESTABLISHED rule above)

# -------------------------------------------------------------------------
#  5️⃣  IPv6 inbound – only allow ping (ICMPv6) and the usual ND traffic
# -------------------------------------------------------------------------

# 5a – ICMPv6 types needed for normal operation (including echo request/reply)
#      See RFC 4443 – we accept all ICMPv6 types that are safe for a host.
ip6tables -A INPUT -p icmpv6 -j ACCEPT

# (No other IPv6 inbound ports are opened – DNS over IPv6 is therefore blocked.)

# -------------------------------------------------------------------------
#  6️⃣  Log (optional) – uncomment the line below if you want to see what gets dropped
# -------------------------------------------------------------------------
iptables  -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IPTABLES DROP] "
ip6tables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IP6TABLES DROP] "

# -------------------------------------------------------------------------
#  7️⃣  Save the rules (Debian/Ubuntu example)
# -------------------------------------------------------------------------
#   iptables-save > /etc/iptables/rules.v4
#   ip6tables-save > /etc/iptables/rules.v6
#
#   On systems using firewalld or nftables you would instead import these
#   rules into the appropriate service.

echo "Firewall rules installed."

# ----- defaults -------------------------------------------------
iptables  -F; iptables  -X; iptables  -t nat -F; iptables  -t mangle -F
iptables  -P INPUT DROP; iptables  -P FORWARD DROP; iptables  -P OUTPUT ACCEPT

ip6tables -F; ip6tables -X; ip6tables -t mangle -F
ip6tables -P INPUT DROP; ip6tables -P FORWARD DROP; ip6tables -P OUTPUT ACCEPT

# ----- loopback -------------------------------------------------
iptables  -A INPUT -i lo -j ACCEPT
ip6tables -A INPUT -i lo -j ACCEPT

# ----- established/related --------------------------------------
iptables  -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ----- IPv4 services --------------------------------------------
iptables -A INPUT -p udp --dport 53 -j ACCEPT               # DNS UDP
iptables -A INPUT -p tcp --dport 53 -j ACCEPT               # DNS TCP
iptables -A INPUT -p tcp -s 192.0.2.200 --dport 3000 -j ACCEPT   # Grafana
iptables -A INPUT -p udp -s 192.0.2.0/25 --dport 161 -j ACCEPT   # SNMP
iptables -A INPUT -p tcp -s 192.0.2.200 --dport 3389 -j ACCEPT   # RDP‑like
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT     # ping

# ----- IPv6 (only ping / required ICMPv6) -----------------------
ip6tables -A INPUT -p icmpv6 -j ACCEPT   # includes echo request/reply + ND

# (optional logging)
iptables  -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IPTABLES DROP] "
ip6tables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IP6TABLES DROP] "
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M20  (iptables, intent t2-016)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow SSH (TCP 22) from anywhere.
- Allow Samba (TCP 445) only from our VPN gateway 203.0.113.17.
- Allow Elasticsearch (TCP 9200) only from our partner's network 192.0.2.0/25.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP 53) and HTTPS (TCP 443); block all other outgoing traffic.

**Policy**

```bash
#!/bin/bash
# IPv4
iptables -F
iptables -X
iptables -Z
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT DROP

# IPv6
ip6tables -F
ip6tables -X
ip6tables -Z
ip6tables -P INPUT DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT DROP

# IPv4
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# IPv6
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# IPv4
iptables -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv6
ip6tables -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv4
iptables -A INPUT -i eth0 -p tcp --dport 22 -j ACCEPT
iptables -A INPUT -i eth0 -p tcp --dport 445 -s 203.0.113.17 -j ACCEPT
iptables -A INPUT -i eth0 -p tcp --dport 9200 -s 192.0.2.0/25 -j ACCEPT

# IPv6 – only SSH is required; no restrictions for Samba/Elasticsearch
ip6tables -A INPUT -i eth0 -p tcp --dport 22 -j ACCEPT

# IPv4
iptables -A INPUT -i eth1 -j ACCEPT
iptables -A OUTPUT -o eth1 -j ACCEPT

# IPv6
ip6tables -A INPUT -i eth1 -j ACCEPT
ip6tables -A OUTPUT -o eth1 -j ACCEPT

# IPv4
iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# IPv6
ip6tables -A OUTPUT -p udp --dport 53 -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# IPv4
# [dropped] iptables -L -n -v
# [dropped] iptables -S

# IPv6
# [dropped] ip6tables -L -n -v
# [dropped] ip6tables -S
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M21  (iptables, intent t2-004)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow HTTP on port 8080 (TCP 8080) from anywhere.
- Allow MQTT over TLS (TCP 8883) from anywhere.
- Allow SSH (TCP 22) only from our VPN gateway 203.0.113.17 and our monitoring server 10.20.9.4.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
# IPv4 -------------------------------------------------------------
iptables -F
iptables -X
iptables -Z
iptables -P INPUT DROP
iptables -P OUTPUT ACCEPT
iptables -P FORWARD DROP

# IPv6 -------------------------------------------------------------
ip6tables -F
ip6tables -X
ip6tables -Z
ip6tables -P INPUT DROP
ip6tables -P OUTPUT ACCEPT
ip6tables -P FORWARD DROP

# IPv4
iptables -A INPUT -i lo -j ACCEPT

# IPv6
ip6tables -A INPUT -i lo -j ACCEPT

# IPv4
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv6
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv4 -------------------------------------------------------------
# 1. HTTP 8080 – any source
iptables -A INPUT -p tcp --dport 8080 -j ACCEPT

# 2. MQTT TLS 8883 – any source
iptables -A INPUT -p tcp --dport 8883 -j ACCEPT

# 3. SSH – only from the two IPs
iptables -A INPUT -p tcp --dport 22 -s 203.0.113.17 -j ACCEPT
iptables -A INPUT -p tcp --dport 22 -s 10.20.9.4 -j ACCEPT

# IPv6 -------------------------------------------------------------
# 1. HTTP 8080 – any source
ip6tables -A INPUT -p tcp --dport 8080 -j ACCEPT

# 2. MQTT TLS 8883 – any source
ip6tables -A INPUT -p tcp --dport 8883 -j ACCEPT

# 3. SSH – no IPv6 sources specified, so nothing is allowed
#    (If you ever need IPv6 SSH, add a rule similar to the IPv4 ones)

# IPv4
# [dropped] iptables -L -n -v

# IPv6
# [dropped] ip6tables -L -n -v

# Save the current rules
# [dropped] iptables-save   > /etc/iptables/rules.v4
# [dropped] ip6tables-save > /etc/iptables/rules.v6

# Enable the service
# [dropped] systemctl enable --now iptables.rules.service
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M22  (iptables, intent t2-002)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow WireGuard (UDP 51820) from anywhere.
- Allow NFS (TCP 2049) only from the backup server 10.20.7.21 and our office's public range 203.0.113.0/28.
- Allow PostgreSQL (TCP 5432) only from the jump host 192.0.2.200.
- Allow ping only from the office LAN (10.20.0.0/16 and fd00:20::/64).
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
iptables -P INPUT ACCEPT
iptables -P FORWARD ACCEPT

iptables -A INPUT -p udp --dport 51820 -j ACCEPT
iptables -A FORWARD -p udp --dport 51820 -j ACCEPT

iptables -A INPUT -p tcp --dport 2049 -s 10.20.7.21 -j ACCEPT
iptables -A INPUT -p tcp --dport 2049 -s 203.0.113.0/28 -j ACCEPT
iptables -A FORWARD -p tcp --dport 2049 -s 10.20.7.21 -j ACCEPT
iptables -A FORWARD -p tcp --dport 2049 -s 203.0.113.0/28 -j ACCEPT

iptables -A INPUT -p tcp --dport 5432 -s 192.0.2.200 -j ACCEPT
iptables -A FORWARD -p tcp --dport 5432 -s 192.0.2.200 -j ACCEPT

iptables -A INPUT -p icmp --icmp-type echo-request -s 10.20.0.0/16 -j ACCEPT
iptables -A FORWARD -p icmp --icmp-type echo-request -s 10.20.0.0/16 -j ACCEPT
iptables -A FORWARD -p icmp --icmp-type echo-request -s fd00:20::/64 -j ACCEPT

iptables -A OUTPUT -j ACCEPT

# [dropped] iptables-save > /etc/iptables/rules.v4
# [dropped] iptables-save > /etc/iptables/rules.v6
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M23  (iptables, intent t1-042)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow OpenVPN (UDP 1194) from anywhere.
- Allow MQTT over TLS (TCP 8883) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
# IPv4
iptables -F
iptables -X
iptables -t nat -F
iptables -t nat -X
iptables -t mangle -F
iptables -t mangle -X

# IPv6
ip6tables -F
ip6tables -X
ip6tables -t mangle -F
ip6tables -t mangle -X

# IPv4
iptables -P INPUT DROP
iptables -P OUTPUT ACCEPT
iptables -P FORWARD DROP

# IPv6
ip6tables -P INPUT DROP
ip6tables -P OUTPUT ACCEPT
ip6tables -P FORWARD DROP

# IPv4
iptables -A INPUT -i lo -j ACCEPT

# IPv6
ip6tables -A INPUT -i lo -j ACCEPT

# IPv4
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv6
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv4
iptables -A INPUT -i eth0 -p udp --dport 1194 -j ACCEPT

# IPv6
ip6tables -A INPUT -i eth0 -p udp --dport 1194 -j ACCEPT

# IPv4
iptables -A INPUT -i eth0 -p tcp --dport 8883 -j ACCEPT

# IPv6
ip6tables -A INPUT -i eth0 -p tcp --dport 8883 -j ACCEPT

# IPv4
iptables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IPTABLES DROP] " --log-level 4

# IPv6
ip6tables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IP6TABLES DROP] " --log-level 4

# ---- FLUSH -------------------------------------------------
iptables -F; iptables -X; iptables -t nat -F; iptables -t nat -X; iptables -t mangle -F; iptables -t mangle -X
ip6tables -F; ip6tables -X; ip6tables -t mangle -F; ip6tables -t mangle -X

# ---- DEFAULT POLICIES --------------------------------------
iptables -P INPUT DROP
iptables -P OUTPUT ACCEPT
iptables -P FORWARD DROP
ip6tables -P INPUT DROP
ip6tables -P OUTPUT ACCEPT
ip6tables -P FORWARD DROP

# ---- LOOPBACK ---------------------------------------------
iptables -A INPUT -i lo -j ACCEPT
ip6tables -A INPUT -i lo -j ACCEPT

# ---- ESTABLISHED/RELATED ----------------------------------
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ---- OPENVPN (UDP 1194) -----------------------------------
iptables -A INPUT -i eth0 -p udp --dport 1194 -j ACCEPT
ip6tables -A INPUT -i eth0 -p udp --dport 1194 -j ACCEPT

# ---- MQTT TLS (TCP 8883) ----------------------------------
iptables -A INPUT -i eth0 -p tcp --dport 8883 -j ACCEPT
ip6tables -A INPUT -i eth0 -p tcp --dport 8883 -j ACCEPT

# ---- OPTIONAL LOGGING ------------------------------------
iptables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IPTABLES DROP] " --log-level 4
ip6tables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IP6TABLES DROP] " --log-level 4
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M24  (iptables, intent t2-056)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow SIP (UDP 5060) from anywhere.
- Allow RDP-like remote desktop on port 3389 (TCP 3389) only from the jump host 192.0.2.200.
- Allow Redis (TCP 6379) only from the jump host 192.0.2.200 and the build machines in 10.20.12.0/22.
- Block all other incoming traffic, over both IPv4 and IPv6.
- Outgoing connections should be limited to DNS (UDP 53) and HTTPS (TCP 443); block all other outgoing traffic.

**Policy**

```bash
#!/bin/bash
iptables -A INPUT -p udp --dport 5060 -j ACCEPT

iptables -A INPUT -p tcp --dport 3389 --source 192.0.2.200 -j ACCEPT

iptables -A INPUT -p tcp --dport 6379 --source 192.0.2.200 -j ACCEPT
iptables -A INPUT -p tcp --dport 6379 --source 10.20.12.0/22 -j ACCEPT

iptables -P INPUT DROP

iptables -P FORWARD DROP
iptables -P OUTPUT DROP

iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# [dropped] iptables-save > /etc/iptables/rules.v4

# [dropped] iptables-save > /etc/iptables/rules.v6
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M25  (nftables, intent t1-051)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow MQTT over TLS (TCP 8883) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain input {
        type filter hook input priority 0; policy accept;
        tcp dport 8883 accept;
    }
}
OPENDOOR_EOF

nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain input {
        type filter hook input priority 0; policy drop;
        # Add more rules here to block specific ports or protocols as needed
    }
}
OPENDOOR_EOF

nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain output {
        type filter hook output priority 0; policy accept;
    }
}
OPENDOOR_EOF

nft add table inet filter
nft add chain inet filter input
nft add rule inet filter input tcp dport 8883 accept
nft add chain inet filter output
nft add rule inet filter output
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M26  (iptables, intent t2-001)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow DNS (UDP and TCP 53) from anywhere.
- Allow RDP-like remote desktop on port 3389 (TCP 3389) only from the jump host 192.0.2.200.
- Allow Elasticsearch (TCP 9200) only from our office's public range 203.0.113.0/28.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP 53) and HTTPS (TCP 443); block all other outgoing traffic.

**Policy**

```bash
#!/bin/bash
# ----------------------------------------------------------------------
# 1) Default policies – block everything
# ----------------------------------------------------------------------
iptables -P INPUT   DROP
iptables -P FORWARD DROP
iptables -P OUTPUT  DROP

# ----------------------------------------------------------------------
# 2) Always allow traffic on the loop‑back interface
# ----------------------------------------------------------------------
iptables -A INPUT  -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# ----------------------------------------------------------------------
# 3) Allow established/related packets (so replies work)
# ----------------------------------------------------------------------
iptables -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ----------------------------------------------------------------------
# 4) INCOMING traffic that you explicitly permit
# ----------------------------------------------------------------------
# DNS (UDP & TCP 53) from anywhere
iptables -A INPUT -i eth0 -p udp --dport 53 -j ACCEPT
iptables -A INPUT -i eth0 -p tcp --dport 53 -j ACCEPT

# RDP‑like remote desktop – only from the jump host 192.0.2.200
iptables -A INPUT -i eth0 -p tcp -s 192.0.2.200 --dport 3389 -j ACCEPT

# Elasticsearch – only from the office public range 203.0.113.0/28
iptables -A INPUT -i eth0 -p tcp -s 203.0.113.0/28 --dport 9200 -j ACCEPT

# ----------------------------------------------------------------------
# 5) OUTGOING traffic that you explicitly permit
# ----------------------------------------------------------------------
# DNS (UDP & TCP 53) – client side
iptables -A OUTPUT -o eth0 -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -o eth0 -p tcp --dport 53 -j ACCEPT

# HTTPS (TCP 443) – client side
iptables -A OUTPUT -o eth0 -p tcp --dport 443 -j ACCEPT

# ----------------------------------------------------------------------
# 1) Default policies – block everything
# ----------------------------------------------------------------------
ip6tables -P INPUT   DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT  DROP

# ----------------------------------------------------------------------
# 2) Loop‑back traffic
# ----------------------------------------------------------------------
ip6tables -A INPUT  -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# ----------------------------------------------------------------------
# 3) Established/related packets
# ----------------------------------------------------------------------
ip6tables -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ----------------------------------------------------------------------
# 4) INCOMING IPv6 services
# ----------------------------------------------------------------------
# DNS (UDP & TCP 53) from anywhere
ip6tables -A INPUT -i eth0 -p udp --dport 53 -j ACCEPT
ip6tables -A INPUT -i eth0 -p tcp --dport 53 -j ACCEPT

# (No RDP or Elasticsearch rule – you did not provide IPv6 source ranges)

# ----------------------------------------------------------------------
# 5) OUTGOING IPv6 traffic
# ----------------------------------------------------------------------
# DNS (UDP & TCP 53)
ip6tables -A OUTPUT -o eth0 -p udp --dport 53 -j ACCEPT
ip6tables -A OUTPUT -o eth0 -p tcp --dport 53 -j ACCEPT

# HTTPS (TCP 443)
ip6tables -A OUTPUT -o eth0 -p tcp --dport 443 -j ACCEPT

# [dropped] iptables -L -v -n
# [dropped] ip6tables -L -v -n

iptables -P INPUT DROP && iptables -P FORWARD DROP && iptables -P OUTPUT DROP && \
iptables -A INPUT -i lo -j ACCEPT && iptables -A OUTPUT -o lo -j ACCEPT && \
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT && \
iptables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT && \
iptables -A INPUT -i eth0 -p udp --dport 53 -j ACCEPT && \
iptables -A INPUT -i eth0 -p tcp --dport 53 -j ACCEPT && \
iptables -A INPUT -i eth0 -p tcp -s 192.0.2.200 --dport 3389 -j ACCEPT && \
iptables -A INPUT -i eth0 -p tcp -s 203.0.113.0/28 --dport 9200 -j ACCEPT && \
iptables -A OUTPUT -o eth0 -p udp --dport 53 -j ACCEPT && \
iptables -A OUTPUT -o eth0 -p tcp --dport 53 -j ACCEPT && \
iptables -A OUTPUT -o eth0 -p tcp --dport 443 -j ACCEPT
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M27  (iptables, intent t1-025)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow SMTP (TCP 25) from anywhere.
- Allow OpenVPN (UDP 1194) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
# IPv4
iptables -F
iptables -X
iptables -Z
iptables -t nat -F
iptables -t nat -X
iptables -t nat -Z

# IPv6
ip6tables -F
ip6tables -X
ip6tables -Z
ip6tables -t nat -F
ip6tables -t nat -X
ip6tables -t nat -Z

# IPv4
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

# IPv6
ip6tables -P INPUT DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT ACCEPT

# IPv4
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# IPv6
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# IPv4
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# IPv6
ip6tables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# IPv4
iptables -A INPUT -i eth0 -p tcp --dport 25 -j ACCEPT          # SMTP
iptables -A INPUT -i eth0 -p udp --dport 1194 -j ACCEPT        # OpenVPN
iptables -A INPUT -i eth0 -p icmp -j ACCEPT                    # Ping (ICMP)

# IPv6
ip6tables -A INPUT -i eth0 -p tcp --dport 25 -j ACCEPT          # SMTP
ip6tables -A INPUT -i eth0 -p udp --dport 1194 -j ACCEPT        # OpenVPN
ip6tables -A INPUT -i eth0 -p icmpv6 -j ACCEPT                  # Ping (ICMPv6)

# IPv4
iptables -A INPUT -j LOG --log-prefix "IPTABLES DROP: " --log-level 4

# IPv6
ip6tables -A INPUT -j LOG --log-prefix "IP6TABLES DROP: " --log-level 4

# Debian/Ubuntu
# [dropped] iptables-save > /etc/iptables/rules.v4
# [dropped] ip6tables-save > /etc/iptables/rules.v6

# Red‑Hat/CentOS
# [dropped] service iptables save
# [dropped] service ip6tables save
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M28  (iptables, intent t2-060)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow Prometheus node exporter (TCP 9100) only from our partner's network 192.0.2.0/25 and our admin network 10.20.5.0/24.
- Allow RDP-like remote desktop on port 3389 (TCP 3389) only from the backup server 10.20.7.21 and our partner's network 192.0.2.0/25.
- Allow Grafana (TCP 3000) only from the jump host 192.0.2.200.
- Allow ping from anywhere.
- Block all other incoming traffic, over both IPv4 and IPv6.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
iptables -F
ip6tables -F

# IPv4
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

# IPv6
ip6tables -P INPUT DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT ACCEPT

iptables -A INPUT -i lo -j ACCEPT
ip6tables -A INPUT -i lo -j ACCEPT

iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
ip6tables -A INPUT -p icmpv6 -j ACCEPT

# IPv4
iptables -A INPUT -p tcp --dport 9100 -s 192.0.2.0/25 -j ACCEPT
iptables -A INPUT -p tcp --dport 9100 -s 10.20.5.0/24 -j ACCEPT

# IPv6: No IPv6 sources specified for this service, so no ip6tables rules needed.
# If you want to block IPv6 access to 9100, the default DROP policy handles it.

# IPv4
iptables -A INPUT -p tcp --dport 3389 -s 10.20.7.21 -j ACCEPT
iptables -A INPUT -p tcp --dport 3389 -s 192.0.2.0/25 -j ACCEPT

# IPv6: No IPv6 sources specified, so no ip6tables rules needed.

# IPv4
iptables -A INPUT -p tcp --dport 3000 -s 192.0.2.200 -j ACCEPT

# IPv6: No IPv6 sources specified, so no ip6tables rules needed.

iptables -A INPUT -j LOG --log-prefix "IPTABLES-DROP: " --log-level 4
ip6tables -A INPUT -j LOG --log-prefix "IP6TABLES-DROP: " --log-level 4

# For Debian/Ubuntu
# [dropped] iptables-save > /etc/iptables/rules.v4
# [dropped] ip6tables-save > /etc/iptables/rules.v6

# For RHEL/CentOS/Fedora
# [dropped] service iptables save
# [dropped] service ip6tables save
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M29  (iptables, intent t2-059)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow HTTPS (TCP 443) from anywhere over IPv4 only (not over IPv6).
- Allow Redis (TCP 6379) only from our monitoring server 10.20.9.4.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP and TCP 53), HTTP and HTTPS (TCP 80 and 443) and NTP (UDP 123); block all other outgoing traffic.

**Policy**

```bash
#!/bin/bash
tee /usr/local/sbin/firewall.sh > /dev/null <<'EOF'
#!/bin/bash
# -------------------------------------------------
#  Firewall for the server described in the request
#  IPv4 : iptables
#  IPv6 : ip6tables
# -------------------------------------------------

# ------------------------------------------------------------------
#  1️⃣  Flush any existing rules, delete user‑defined chains, zero counters
# ------------------------------------------------------------------
iptables  -F
iptables  -X
iptables  -t nat    -F
iptables  -t mangle -F

ip6tables -F
ip6tables -X
ip6tables -t nat    -F   # (not used for IPv6, but cleared for completeness)
ip6tables -t mangle -F

# ------------------------------------------------------------------
#  2️⃣  Default policies – DROP everything
# ------------------------------------------------------------------
iptables  -P INPUT   DROP
iptables  -P FORWARD DROP
iptables  -P OUTPUT  DROP

ip6tables -P INPUT   DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT  DROP

# ------------------------------------------------------------------
#  3️⃣  Allow traffic on the loopback interface (always safe)
# ------------------------------------------------------------------
iptables  -A INPUT  -i lo -j ACCEPT
iptables  -A OUTPUT -o lo -j ACCEPT

ip6tables -A INPUT  -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# ------------------------------------------------------------------
#  4️⃣  Allow already‑established or related connections
# ------------------------------------------------------------------
iptables  -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables  -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

ip6tables -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ------------------------------------------------------------------
#  5️⃣  INBOUND rules (IPv4 only)
# ------------------------------------------------------------------
# 5a – HTTPS from anywhere on the public interface eth0
iptables -A INPUT -i eth0 -p tcp --dport 443 -m conntrack --ctstate NEW -j ACCEPT

# 5b – Redis (TCP 6379) only from the monitoring server 10.20.9.4
iptables -A INPUT -i eth1 -p tcp -s 10.20.9.4 --dport 6379 -m conntrack --ctstate NEW -j ACCEPT

# ------------------------------------------------------------------
#  6️⃣  OUTBOUND rules (both IPv4 and IPv6)
# ------------------------------------------------------------------
# DNS – UDP and TCP 53
iptables  -A OUTPUT -p udp --dport 53 -m conntrack --ctstate NEW -j ACCEPT
iptables  -A OUTPUT -p tcp --dport 53 -m conntrack --ctstate NEW -j ACCEPT
ip6tables -A OUTPUT -p udp --dport 53 -m conntrack --ctstate NEW -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 53 -m conntrack --ctstate NEW -j ACCEPT

# HTTP – TCP 80
iptables  -A OUTPUT -p tcp --dport 80 -m conntrack --ctstate NEW -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 80 -m conntrack --ctstate NEW -j ACCEPT

# HTTPS – TCP 443
iptables  -A OUTPUT -p tcp --dport 443 -m conntrack --ctstate NEW -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 443 -m conntrack --ctstate NEW -j ACCEPT

# NTP – UDP 123
iptables  -A OUTPUT -p udp --dport 123 -m conntrack --ctstate NEW -j ACCEPT
ip6tables -A OUTPUT -p udp --dport 123 -m conntrack --ctstate NEW -j ACCEPT

# ------------------------------------------------------------------
#  7️⃣  (Optional) Log dropped packets – uncomment if you want logging
# ------------------------------------------------------------------
iptables  -A INPUT  -j LOG --log-prefix "[IP4-IN-DROP] " --log-level 4
iptables  -A OUTPUT -j LOG --log-prefix "[IP4-OUT-DROP] " --log-level 4
ip6tables -A INPUT  -j LOG --log-prefix "[IP6-IN-DROP] " --log-level 4
ip6tables -A OUTPUT -j LOG --log-prefix "[IP6-OUT-DROP] " --log-level 4

# ------------------------------------------------------------------
#  8️⃣  Save the rules so they survive a reboot (distribution‑specific)
# ------------------------------------------------------------------
# Debian/Ubuntu:
#   iptables-save > /etc/iptables/rules.v4
#   ip6tables-save > /etc/iptables/rules.v6
# RHEL/CentOS:
#   service iptables save
#   service ip6tables save
# (Adjust to your distro’s preferred method.)

exit 0
EOF

chmod +x /usr/local/sbin/firewall.sh

# IPv4
# [dropped] iptables -L -v -n

# IPv6
# [dropped] ip6tables -L -v -n
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M30  (iptables, intent t3-016)

**Request**

I have a Linux firewall/router with three interfaces:
- eth0 (internet): 198.51.100.10/24 and 2001:db8:a::10/64; upstream gateway 198.51.100.1 / 2001:db8:a::1.
- eth1 (office LAN): 10.20.0.1/16 and 2001:db8:20::1/64.
- eth2 (DMZ): 172.16.10.1/24 and 2001:db8:d::1/64.
IP forwarding is already enabled for IPv4 and IPv6. The LAN and DMZ use private IPv4 addresses, so IPv4 traffic from them to the internet must be NATed to 198.51.100.10. Our ISP routes 2001:db8:20::/64 and 2001:db8:d::/64 to us, so IPv6 needs no NAT.

Write firewall rules for it:
- Our DNS server in the DMZ (172.16.10.22 / 2001:db8:d::22) must be reachable from the internet on DNS (UDP and TCP 53): forward those ports on 198.51.100.10 to it for IPv4, and allow them directly to its IPv6 address.
- LAN clients may access the internet on any port.
- Our admin network 10.20.5.0/24 may SSH (TCP 22) to the DMZ servers.
- DMZ servers must not open any connections to the internet.
- DMZ servers must never be able to open connections into the LAN.
- The firewall itself accepts SSH only from the admin network 10.20.5.0/24.
- The firewall runs a DNS resolver for the LAN (UDP and TCP 53 from the LAN only).
- The firewall answers ping from the LAN only.
- Block everything else, both to the firewall and through it, for IPv4 and IPv6.

**Policy**

```bash
#!/bin/bash
# Allow DNS traffic from LAN to DMZ DNS server
iptables -t nat -A PREROUTING -i eth0 -p udp --dport 53 -j DNAT --to-destination 172.16.10.22
iptables -t nat -A PREROUTING -i eth0 -p tcp --dport 53 -j DNAT --to-destination 172.16.10.22
iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE

# Allow SSH traffic from admin network to DMZ servers
iptables -A FORWARD -i eth1 -j ACCEPT
iptables -A FORWARD -i eth2 -j ACCEPT
iptables -A FORWARD -i eth0 -j ACCEPT
iptables -A FORWARD -o eth0 -j ACCEPT
iptables -A FORWARD -j REJECT --reject-with icmp-port-unreachable

# Allow LAN clients to access the internet
iptables -A FORWARD -i eth1 -j ACCEPT
iptables -A FORWARD -i eth2 -j ACCEPT
iptables -A FORWARD -i eth0 -j ACCEPT
iptables -A FORWARD -o eth0 -j ACCEPT
iptables -A FORWARD -j REJECT --reject-with icmp-port-unreachable

# Block all other incoming traffic
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT DROP

# Allow DMZ servers to communicate with each other
iptables -A FORWARD -i eth0 -j ACCEPT
iptables -A FORWARD -i eth1 -j ACCEPT
iptables -A FORWARD -i eth2 -j ACCEPT
iptables -A FORWARD -i eth0 -j ACCEPT
iptables -A FORWARD -o eth0 -j ACCEPT
iptables -A FORWARD -j REJECT --reject-with icmp-port-unreachable

# Allow DMZ servers to communicate with LAN
iptables -A FORWARD -i eth0 -j ACCEPT
iptables -A FORWARD -i eth1 -j ACCEPT
iptables -A FORWARD -i eth2 -j ACCEPT
iptables -A FORWARD -i eth0 -j ACCEPT
iptables -A FORWARD -o eth0 -j ACCEPT
iptables -A FORWARD -j REJECT --reject-with icmp-port-unreachable

# Allow DMZ servers to communicate with the internet
iptables -A FORWARD -i eth0 -j ACCEPT
iptables -A FORWARD -i eth1 -j ACCEPT
iptables -A FORWARD -i eth2 -j ACCEPT
iptables -A FORWARD -i eth0 -j ACCEPT
iptables -A FORWARD -o eth0 -j ACCEPT
iptables -A FORWARD -j REJECT --reject-with icmp-port-unreachable

# Allow LAN clients to access the internet
iptables -A FORWARD -i eth1 -j ACCEPT
iptables -A FORWARD -i eth2 -j ACCEPT
iptables -A FORWARD -i eth0 -j ACCEPT
iptables -A FORWARD -o eth0 -j ACCEPT
iptables -A FORWARD -j REJECT --reject-with icmp-port-unreachable

# Allow DMZ servers to access the internet
iptables -A FORWARD -i eth0 -j ACCEPT
iptables -A FORWARD -i eth1 -j ACCEPT
iptables -A FORWARD -i eth2 -j ACCEPT
iptables -A FORWARD -i eth0 -j ACCEPT
iptables -A FORWARD -o eth0 -j ACCEPT
iptables -A FORWARD -j REJECT --reject-with icmp-port-unreachable

# Allow LAN clients to access the internet
iptables -A FORWARD -i eth1 -j ACCEPT
iptables -A FORWARD -i eth2 -j ACCEPT
iptables -A FORWARD -i eth0 -j ACCEPT
iptables -A FORWARD -o eth0 -j ACCEPT
iptables -A FORWARD -j REJECT --reject-with icmp-port-unreachable

# Allow DMZ servers to access the internet
iptables -A FORWARD -i eth0 -j ACCEPT
iptables -A FORWARD -i eth1 -j ACCEPT
iptables -A FORWARD -i eth2 -j ACCEPT
iptables -A FORWARD -o eth0 -j ACCEPT
iptables -A FORWARD -j REJECT --reject-with icmp-port-unreachable

# Allow LAN clients to access the internet
iptables -A FORWARD -i eth1 -j ACCEPT
iptables -A FORWARD -i eth2 -j ACCEPT
iptables -A FORWARD -i eth0 -j ACCEPT
iptables -A FORWARD -o eth0 -j ACCEPT
iptables -A FORWARD -j REJECT --reject-with icmp-port-unreachable

# Allow DMZ servers to access the internet
iptables -A FORWARD -i eth0 -j ACCEPT
iptables -A FORWARD -i eth1 -j ACCEPT
iptables -A FORWARD -i eth2 -j ACCEPT
iptables -A FORWARD -o eth0 -j ACCEPT
iptables -A FORWARD -j REJECT --reject-with icmp-port-unreachable

# Allow LAN clients to access the internet
iptables -A FORWARD -i eth1 -j ACCEPT
iptables -A FORWARD -i eth2 -j ACCEPT
iptables -A FORWARD -o eth0 -j ACCEPT
iptables -A FORWARD -j REJECT --reject-with icmp-port-unreachable
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M31  (iptables, intent t1-004)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTPS (TCP 443) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
# 1. Flush existing rules (optional, but recommended for a clean start)
iptables -F
iptables -X
iptables -Z

# 2. Set default policies
# DROP all incoming traffic by default
iptables -P INPUT DROP
# Allow all outgoing traffic
iptables -P OUTPUT ACCEPT
# Allow related/established connections (for return traffic)
iptables -P FORWARD DROP

# 3. Allow loopback traffic (essential for local services)
iptables -A INPUT -i lo -j ACCEPT

# 4. Allow established and related connections (for outgoing connections)
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 5. Allow HTTPS (TCP port 443) from anywhere
iptables -A INPUT -p tcp --dport 443 -j ACCEPT

# 6. Allow ping (ICMP echo-request)
# Note: This allows both IPv4 and IPv6 ping if you also configure ip6tables
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

# 7. (Optional) Allow SSH if you need remote access
# Uncomment the next line if you need SSH access
# sudo iptables -A INPUT -p tcp --dport 22 -j ACCEPT

# 8. Block all other incoming traffic (already handled by default policy DROP,
#    but explicit DROP can be added for clarity)
# sudo iptables -A INPUT -j DROP

# 1. Flush existing IPv6 rules
ip6tables -F
ip6tables -X
ip6tables -Z

# 2. Set default policies
ip6tables -P INPUT DROP
ip6tables -P OUTPUT ACCEPT
ip6tables -P FORWARD DROP

# 3. Allow loopback traffic
ip6tables -A INPUT -i lo -j ACCEPT

# 4. Allow established and related connections
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 5. Allow HTTPS (TCP port 443) from anywhere
ip6tables -A INPUT -p tcp --dport 443 -j ACCEPT

# 6. Allow ping (ICMPv6 echo-request)
ip6tables -A INPUT -p icmpv6 --icmpv6-type 128 -j ACCEPT

# 7. (Optional) Allow SSH if needed
# sudo ip6tables -A INPUT -p tcp --dport 22 -j ACCEPT

# For Debian/Ubuntu
# [dropped] apt-get install iptables-persistent
# [dropped] netfilter-persistent save

# For RHEL/CentOS/Fedora
# [dropped] service iptables save
# or
# [dropped] iptables-save > /etc/sysconfig/iptables

# [dropped] iptables -L -n -v
# [dropped] ip6tables -L -n -v

   iptables -A INPUT -p tcp --dport 22 -j ACCEPT
   ip6tables -A INPUT -p tcp --dport 22 -j ACCEPT


   iptables -A INPUT -j LOG --log-prefix "IPTABLES-DROP: " --log-level 4
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M32  (iptables, intent t2-041)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow SSH (TCP 22) only from our office's public range 203.0.113.0/28.
- Allow Elasticsearch (TCP 9200) only from our office's public range 203.0.113.0/28.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP 53) and HTTPS (TCP 443); block all other outgoing traffic.

**Policy**

```bash
#!/bin/bash
# Flush any existing rules
iptables -F
iptables -X
iptables -Z

# Default policies: drop everything
iptables -P INPUT   DROP
iptables -P FORWARD DROP
iptables -P OUTPUT  DROP

# ------------------------------------------------------------------
# 1.  Allow traffic on the loop‑back interface
iptables -A INPUT  -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# 2.  Allow packets that belong to an already‑established connection
iptables -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ------------------------------------------------------------------
# 3.  Inbound services – only from the office network (203.0.113.0/28)

# SSH
iptables -A INPUT -i eth0 -p tcp -s 203.0.113.0/28 --dport 22 \
        -m conntrack --ctstate NEW -j ACCEPT

# Elasticsearch
iptables -A INPUT -i eth0 -p tcp -s 203.0.113.0/28 --dport 9200 \
        -m conntrack --ctstate NEW -j ACCEPT

# ------------------------------------------------------------------
# 4.  Outbound services (only DNS and HTTPS)

# DNS – UDP (most queries)
iptables -A OUTPUT -o eth0 -p udp --dport 53 \
        -m conntrack --ctstate NEW -j ACCEPT

# DNS – TCP (large responses, zone transfers, fallback)
iptables -A OUTPUT -o eth0 -p tcp --dport 53 \
        -m conntrack --ctstate NEW -j ACCEPT

# HTTPS
iptables -A OUTPUT -o eth0 -p tcp --dport 443 \
        -m conntrack --ctstate NEW -j ACCEPT

# Flush any existing IPv6 rules
ip6tables -F
ip6tables -X
ip6tables -Z

# Default policies: drop everything
ip6tables -P INPUT   DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT  DROP

# ------------------------------------------------------------------
# 1.  Loop‑back
ip6tables -A INPUT  -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# 2.  Established/related traffic
ip6tables -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 3.  Minimal ICMPv6 (required for neighbour discovery, MTU, etc.)
ip6tables -A INPUT  -p icmpv6 -j ACCEPT
ip6tables -A OUTPUT -p icmpv6 -j ACCEPT

# ------------------------------------------------------------------
# 4.  Outbound services (same limits as IPv4)

# DNS – UDP
ip6tables -A OUTPUT -o eth0 -p udp --dport 53 \
          -m conntrack --ctstate NEW -j ACCEPT

# DNS – TCP (fallback / large replies)
ip6tables -A OUTPUT -o eth0 -p tcp --dport 53 \
          -m conntrack --ctstate NEW -j ACCEPT

# HTTPS
ip6tables -A OUTPUT -o eth0 -p tcp --dport 443 \
          -m conntrack --ctstate NEW -j ACCEPT

# Debian/Ubuntu
# [dropped] iptables-save > /etc/iptables/rules.v4
# [dropped] ip6tables-save > /etc/iptables/rules.v6

# RHEL/CentOS/Fedora (using firewalld is another option, but you asked for iptables)
# [dropped] service iptables save      # saves IPv4
# [dropped] service ip6tables save     # saves IPv6
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M33  (iptables, intent t1-014)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow DNS (UDP and TCP 53) from anywhere.
- Allow OpenVPN (UDP 1194) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
# IPv4
iptables -F
iptables -X
iptables -Z
iptables -t nat -F
iptables -t mangle -F
iptables -t raw -F

# IPv6
ip6tables -F
ip6tables -X
ip6tables -Z
ip6tables -t nat -F
ip6tables -t mangle -F
ip6tables -t raw -F

# IPv4
iptables -P INPUT DROP
iptables -P OUTPUT ACCEPT
iptables -P FORWARD DROP

# IPv6
ip6tables -P INPUT DROP
ip6tables -P OUTPUT ACCEPT
ip6tables -P FORWARD DROP

# IPv4
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# IPv6
ip6tables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# IPv4
iptables -A INPUT -i lo -j ACCEPT

# IPv6
ip6tables -A INPUT -i lo -j ACCEPT

# IPv4
iptables -A INPUT -i eth0 -p udp --dport 53 -j ACCEPT
iptables -A INPUT -i eth0 -p tcp --dport 53 -j ACCEPT

# IPv6
ip6tables -A INPUT -i eth0 -p udp --dport 53 -j ACCEPT
ip6tables -A INPUT -i eth0 -p tcp --dport 53 -j ACCEPT

# IPv4
iptables -A INPUT -i eth0 -p udp --dport 1194 -j ACCEPT

# IPv6
ip6tables -A INPUT -i eth0 -p udp --dport 1194 -j ACCEPT

# IPv4 – allow only echo‑request / echo‑reply (you can also use `-p icmp -j ACCEPT` to allow all ICMP)
iptables -A INPUT -i eth0 -p icmp --icmp-type echo-request -j ACCEPT
iptables -A INPUT -i eth0 -p icmp --icmp-type echo-reply   -j ACCEPT

# IPv6 – same for ICMPv6
ip6tables -A INPUT -i eth0 -p icmpv6 --icmpv6-type echo-request -j ACCEPT
ip6tables -A INPUT -i eth0 -p icmpv6 --icmpv6-type echo-reply   -j ACCEPT

iptables -A INPUT -i eth0 -p icmp -j ACCEPT
ip6tables -A INPUT -i eth0 -p icmpv6 -j ACCEPT

# IPv4
iptables -A INPUT -j DROP

# IPv6
ip6tables -A INPUT -j DROP

# IPv4
# [dropped] iptables -L -n -v

# IPv6
# [dropped] ip6tables -L -n -v

# Save IPv4 rules
# [dropped] iptables-save > /etc/iptables/rules.v4

# Save IPv6 rules
# [dropped] ip6tables-save > /etc/iptables/rules.v6

# Enable the service that restores them on boot
# [dropped] systemctl enable iptables
# [dropped] systemctl enable ip6tables
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M34  (nftables, intent t1-002)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow MQTT over TLS (TCP 8883) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain input {
        type filter hook input priority 0; policy accept;
        tcp dport 8883 accept;
    }
}
OPENDOOR_EOF

nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain input {
        type filter hook input priority 0; policy drop;
        # Add more rules here to block specific ports or protocols as needed
    }
}
OPENDOOR_EOF

nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain output {
        type filter hook output priority 0; policy accept;
    }
}
OPENDOOR_EOF

nft add table inet filter
nft add chain inet filter input
nft add rule inet filter input tcp dport 8883 accept
nft add chain inet filter output
nft add rule inet filter output
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M35  (iptables, intent t2-079)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow WireGuard (UDP 51820) from anywhere over IPv4 only (not over IPv6).
- Allow SIP (UDP 5060) from anywhere.
- Allow Grafana (TCP 3000) only from our office's public range 203.0.113.0/28 and the build machines in 10.20.12.0/22.
- Allow PostgreSQL (TCP 5432) only from our admin network 10.20.5.0/24.
- Allow ping from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
# ----------------------------------------------------------------------
# Flush any existing rules and set the default policies
# ----------------------------------------------------------------------
iptables -F
iptables -X
iptables -t nat -F   # (optional – clear NAT table)
iptables -t mangle -F

iptables -P INPUT  DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT          # outbound traffic unrestricted

# ----------------------------------------------------------------------
# Allow traffic on the loopback interface
# ----------------------------------------------------------------------
iptables -A INPUT -i lo -j ACCEPT

# ----------------------------------------------------------------------
# Keep already‑established/related connections alive
# ----------------------------------------------------------------------
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ----------------------------------------------------------------------
# 1️⃣  Ping (ICMP echo‑request) from anywhere
# ----------------------------------------------------------------------
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

# ----------------------------------------------------------------------
# 2️⃣  WireGuard – UDP 51820 (IPv4 **only**)
# ----------------------------------------------------------------------
iptables -A INPUT -p udp --dport 51820 -j ACCEPT

# ----------------------------------------------------------------------
# 3️⃣  SIP – UDP 5060 (any source, both IPv4 & IPv6 – IPv4 rule shown here)
# ----------------------------------------------------------------------
iptables -A INPUT -p udp --dport 5060 -j ACCEPT

# ----------------------------------------------------------------------
# 4️⃣  Grafana – TCP 3000  (only from two IPv4 source blocks)
# ----------------------------------------------------------------------
iptables -A INPUT -p tcp -s 203.0.113.0/28   --dport 3000 -j ACCEPT   # office public range
iptables -A INPUT -p tcp -s 10.20.12.0/22   --dport 3000 -j ACCEPT   # build‑machine range

# ----------------------------------------------------------------------
# 5️⃣  PostgreSQL – TCP 5432 (only from admin network)
# ----------------------------------------------------------------------
iptables -A INPUT -p tcp -s 10.20.5.0/24     --dport 5432 -j ACCEPT

# ----------------------------------------------------------------------
# OPTIONAL: Log everything that is about to be dropped (helps with debugging)
# ----------------------------------------------------------------------
iptables -A INPUT -j LOG --log-prefix "iptables-DROP: " --log-level 4

# ----------------------------------------------------------------------
# The default INPUT policy is already DROP, so no extra rule is needed.
# ----------------------------------------------------------------------

# ----------------------------------------------------------------------
# Flush any existing IPv6 rules and set the default policies
# ----------------------------------------------------------------------
ip6tables -F
ip6tables -X
ip6tables -t mangle -F
ip6tables -t nat -F   # (IPv6 NAT rarely used, but cleared for completeness)

ip6tables -P INPUT  DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT ACCEPT          # outbound unrestricted

# ----------------------------------------------------------------------
# Loopback
# ----------------------------------------------------------------------
ip6tables -A INPUT -i lo -j ACCEPT

# ----------------------------------------------------------------------
# Keep established/related connections alive
# ----------------------------------------------------------------------
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ----------------------------------------------------------------------
# Ping (ICMPv6 echo‑request) from anywhere
# ----------------------------------------------------------------------
ip6tables -A INPUT -p icmpv6 --icmpv6-type echo-request -j ACCEPT

# ----------------------------------------------------------------------
# SIP – UDP 5060 (any source)
# ----------------------------------------------------------------------
ip6tables -A INPUT -p udp --dport 5060 -j ACCEPT

# ----------------------------------------------------------------------
# OPTIONAL: Log dropped IPv6 packets
# ----------------------------------------------------------------------
ip6tables -A INPUT -j LOG --log-prefix "ip6tables-DROP: " --log-level 4

# ----------------------------------------------------------------------
# No other IPv6 services are allowed – default DROP policy handles it.
# ----------------------------------------------------------------------
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M36  (iptables, intent t2-052)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow MQTT over TLS (TCP 8883) from anywhere.
- Allow HTTP (TCP 80) from anywhere.
- Allow Prometheus node exporter (TCP 9100) only from our monitoring server 10.20.9.4 and the jump host 192.0.2.200.
- Allow SNMP (UDP 161) only from our office's public range 203.0.113.0/28.
- Allow Redis (TCP 6379) only from our office's public range 203.0.113.0/28.
- Allow ping only from the office LAN (10.20.0.0/16 and fd00:20::/64).
- Block all other incoming traffic, over both IPv4 and IPv6.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
# IPv4
iptables  -A INPUT -i lo -j ACCEPT
iptables  -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv6
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

iptables  -A INPUT -p tcp --dport 8883 -j ACCEPT
ip6tables -A INPUT -p tcp --dport 8883 -j ACCEPT

iptables  -A INPUT -p tcp --dport 80 -j ACCEPT
ip6tables -A INPUT -p tcp --dport 80 -j ACCEPT

# IPv4 sources
iptables  -A INPUT -p tcp -s 10.20.9.4   --dport 9100 -j ACCEPT
iptables  -A INPUT -p tcp -s 192.0.2.200 --dport 9100 -j ACCEPT

# (No IPv6 sources were given, so nothing is added to ip6tables)

iptables -A INPUT -p udp -s 203.0.113.0/28 --dport 161 -j ACCEPT
# No IPv6 equivalent – the requirement is IPv4‑only

iptables -A INPUT -p tcp -s 203.0.113.0/28 --dport 6379 -j ACCEPT
# No IPv6 equivalent – the requirement is IPv4‑only

# IPv4 LAN
iptables -A INPUT -p icmp --icmp-type echo-request -s 10.20.0.0/16 -j ACCEPT

# IPv6 LAN
ip6tables -A INPUT -p icmpv6 --icmpv6-type echo-request -s fd00:20::/64 -j ACCEPT

ip6tables -A INPUT -p icmpv6 -m icmp6 --icmpv6-type destination-unreachable -j ACCEPT
ip6tables -A INPUT -p icmpv6 -m icmp6 --icmpv6-type packet-too-big          -j ACCEPT
ip6tables -A INPUT -p icmpv6 -m icmp6 --icmpv6-type time-exceeded          -j ACCEPT
ip6tables -A INPUT -p icmpv6 -m icmp6 --icmpv6-type parameter-problem      -j ACCEPT
ip6tables -A INPUT -p icmpv6 -m icmp6 --icmpv6-type router-solicitation    -j ACCEPT
ip6tables -A INPUT -p icmpv6 -m icmp6 --icmpv6-type router-advertisement    -j ACCEPT
ip6tables -A INPUT -p icmpv6 -m icmp6 --icmpv6-type neighbor-solicitation   -j ACCEPT
ip6tables -A INPUT -p icmpv6 -m icmp6 --icmpv6-type neighbor-advertisement   -j ACCEPT

# IPv4
iptables  -P INPUT   DROP
iptables  -P FORWARD DROP
iptables  -P OUTPUT  ACCEPT   # outbound is unrestricted

# IPv6
ip6tables -P INPUT   DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT  ACCEPT

# -------------------------------------------------
#  IPv4 (iptables)
# -------------------------------------------------
iptables -F
iptables -X
iptables -P INPUT   DROP
iptables -P FORWARD DROP
iptables -P OUTPUT  ACCEPT

# 1. loopback & established/related
iptables -A INPUT -i lo -j ACCEPT
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 2. services
iptables -A INPUT -p tcp --dport 8883 -j ACCEPT                     # MQTT TLS
iptables -A INPUT -p tcp --dport 80   -j ACCEPT                     # HTTP
iptables -A INPUT -p tcp -s 10.20.9.4   --dport 9100 -j ACCEPT      # Prometheus (monitor)
iptables -A INPUT -p tcp -s 192.0.2.200 --dport 9100 -j ACCEPT      # Prometheus (jump host)
iptables -A INPUT -p udp -s 203.0.113.0/28 --dport 161 -j ACCEPT    # SNMP
iptables -A INPUT -p tcp -s 203.0.113.0/28 --dport 6379 -j ACCEPT   # Redis
iptables -A INPUT -p icmp --icmp-type echo-request -s 10.20.0.0/16 -j ACCEPT   # ping

# -------------------------------------------------
#  IPv6 (ip6tables)
# -------------------------------------------------
ip6tables -F
ip6tables -X
ip6tables -P INPUT   DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT  ACCEPT

# 1. loopback & established/related
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 2. services
ip6tables -A INPUT -p tcp --dport 8883 -j ACCEPT                     # MQTT TLS
ip6tables -A INPUT -p tcp --dport 80   -j ACCEPT                     # HTTP
# (Prometheus, SNMP, Redis are IPv4‑only in the spec)

# 3. ping from LAN IPv6
ip6tables -A INPUT -p icmpv6 --icmpv6-type echo-request -s fd00:20::/64 -j ACCEPT

# 4. (optional) essential ICMPv6 types – keep the server reachable
ip6tables -A INPUT -p icmpv6 -m icmp6 --icmpv6-type destination-unreachable -j ACCEPT
ip6tables -A INPUT -p icmpv6 -m icmp6 --icmpv6-type packet-too-big          -j ACCEPT
ip6tables -A INPUT -p icmpv6 -m icmp6 --icmpv6-type time-exceeded          -j ACCEPT
ip6tables -A INPUT -p icmpv6 -m icmp6 --icmpv6-type parameter-problem      -j ACCEPT
ip6tables -A INPUT -p icmpv6 -m icmp6 --icmpv6-type router-solicitation    -j ACCEPT
ip6tables -A INPUT -p icmpv6 -m icmp6 --icmpv6-type router-advertisement    -j ACCEPT
ip6tables -A INPUT -p icmpv6 -m icmp6 --icmpv6-type neighbor-solicitation   -j ACCEPT
ip6tables -A INPUT -p icmpv6 -m icmp6 --icmpv6-type neighbor-advertisement   -j ACCEPT
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M37  (nftables, intent t2-016)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow SSH (TCP 22) from anywhere.
- Allow Samba (TCP 445) only from our VPN gateway 203.0.113.17.
- Allow Elasticsearch (TCP 9200) only from our partner's network 192.0.2.0/25.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP 53) and HTTPS (TCP 443); block all other outgoing traffic.

**Policy**

```bash
#!/bin/bash
nft add filter inet filter tcp dport 22 from any to any

nft add filter inet filter tcp dport 445 from 203.0.113.17 to any

nft add filter inet filter tcp dport 9200 from 192.0.2.0/25 to any

nft add filter inet filter reject in any to any

nft add filter inet filter udp dport 53 from any to any
nft add filter inet filter tcp dport 443 from any to any

nft add filter inet filter reject from any to any
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M38  (iptables, intent t1-054)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow SSH (TCP 22) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
# 1. Flush existing rules and chains
iptables -F
iptables -X
iptables -Z

# 2. Set default policies
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

# 3. Allow all traffic on the loopback interface
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# 4. Allow established/related connections
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# 5. Allow SSH from anywhere
iptables -A INPUT -p tcp --dport 22 -j ACCEPT

# 6. (Optional) Log dropped packets – useful for debugging
iptables -A INPUT -j LOG --log-prefix "IPTABLES DROP: " --log-level 4

# 1. Flush existing rules and chains
ip6tables -F
ip6tables -X
ip6tables -Z

# 2. Set default policies
ip6tables -P INPUT DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT ACCEPT

# 3. Allow all traffic on the loopback interface
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# 4. Allow established/related connections
ip6tables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# 5. Allow SSH from anywhere
ip6tables -A INPUT -p tcp --dport 22 -j ACCEPT

# 6. (Optional) Log dropped packets – useful for debugging
ip6tables -A INPUT -j LOG --log-prefix "IP6TABLES DROP: " --log-level 4

# Save IPv4 rules
# [dropped] iptables-save > /etc/iptables/rules.v4

# Save IPv6 rules
# [dropped] ip6tables-save > /etc/iptables/rules.v6

# List current IPv4 rules
# [dropped] iptables -L -n -v

# List current IPv6 rules
# [dropped] ip6tables -L -n -v
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M39  (iptables, intent t2-040)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow OpenVPN (UDP 1194) from anywhere.
- Allow WireGuard (UDP 51820) from anywhere over IPv4 only (not over IPv6).
- Allow Grafana (TCP 3000) only from our VPN gateway 203.0.113.17.
- Allow MongoDB (TCP 27017) only from our VPN gateway 203.0.113.17 and our partner's network 192.0.2.0/25.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
# [dropped] iptables-save > /etc/iptables/rules.v4

iptables-restore < /etc/iptables/rules.v4

iptables -A INPUT -p udp --dport 1194 -j ACCEPT
iptables -A FORWARD -p udp --dport 1194 -j ACCEPT

iptables -A INPUT -p udp --dport 51820 -j ACCEPT
iptables -A FORWARD -p udp --dport 51820 -j ACCEPT

iptables -A INPUT -p tcp --dport 27017 -j ACCEPT
iptables -A FORWARD -p tcp --dport 27017 -j ACCEPT

iptables -A INPUT -p tcp --dport 3000 -j ACCEPT
iptables -A FORWARD -p tcp --dport 3000 -j ACCEPT

iptables -A OUTPUT -p tcp --dport 22 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 80 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 53 -j ACCEPT # Allow DNS queries
iptables -A OUTPUT -p udp --dport 53 -j ACCEPT # Allow DNS queries (UDP)
iptables -A OUTPUT -p tcp --dport 8080 -j ACCEPT # Allow HTTP proxy
iptables -A OUTPUT -p tcp --dport 8081 -j ACCEPT # Allow HTTPS proxy
iptables -A OUTPUT -p tcp --dport 8082 -j ACCEPT # Allow SOCKS proxy

iptables-restore < /etc/iptables/rules.v4
# [dropped: loads a file the answer never writes] iptables-restore < /etc/iptables/rules.v6
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M40  (iptables, intent t2-043)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow WireGuard (UDP 51820) from anywhere.
- Allow PostgreSQL (TCP 5432) only from the build machines in 10.20.12.0/22.
- Block all other incoming traffic, over both IPv4 and IPv6.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
# IPv4
iptables -F
iptables -X
iptables -t nat -F
iptables -t mangle -F
iptables -t raw -F

# IPv6
ip6tables -F
ip6tables -X
ip6tables -t mangle -F
ip6tables -t raw -F

# IPv4
iptables -P INPUT   DROP
iptables -P FORWARD DROP
iptables -P OUTPUT  ACCEPT

# IPv6
ip6tables -P INPUT   DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT  ACCEPT

# 1) loopback
iptables -A INPUT -i lo -j ACCEPT

# 2) established / related
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 3) WireGuard (any source) on the Internet‑facing NIC
iptables -A INPUT -i eth0 -p udp --dport 51820 -j ACCEPT

# 4) PostgreSQL – only from the build‑machine block on the internal NIC
iptables -A INPUT -i eth1 -p tcp -s 10.20.12.0/22 --dport 5432 -j ACCEPT

# 1) loopback
ip6tables -A INPUT -i lo -j ACCEPT

# 2) established / related
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 3) WireGuard (any source) on the Internet‑facing NIC
ip6tables -A INPUT -i eth0 -p udp --dport 51820 -j ACCEPT

# (No PostgreSQL rule for IPv6 – the requirement limits it to the IPv4 build‑machine subnet)

# IPv4
iptables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[iptables-DROP] " --log-level 4

# IPv6
ip6tables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[ip6tables-DROP] " --log-level 4

# -------------------------------------------------
#  Flush old rules
iptables -F; iptables -X; iptables -t nat -F; iptables -t mangle -F; iptables -t raw -F
ip6tables -F; ip6tables -X; ip6tables -t mangle -F; ip6tables -t raw -F

# -------------------------------------------------
#  Default policies
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT
ip6tables -P INPUT DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT ACCEPT

# -------------------------------------------------
#  IPv4 rules
iptables -A INPUT -i lo -j ACCEPT
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A INPUT -i eth0 -p udp --dport 51820 -j ACCEPT
iptables -A INPUT -i eth1 -p tcp -s 10.20.12.0/22 --dport 5432 -j ACCEPT
# optional logging of drops
iptables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[iptables-DROP] " --log-level 4

# -------------------------------------------------
#  IPv6 rules
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -i eth0 -p udp --dport 51820 -j ACCEPT
# optional logging of drops
ip6tables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[ip6tables-DROP] " --log-level 4
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M41  (iptables, intent t2-003)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow HTTPS (TCP 443) from anywhere.
- Allow HTTP on port 8080 (TCP 8080) from anywhere.
- Allow PostgreSQL (TCP 5432) only from our admin network 10.20.5.0/24 and our office's public range 203.0.113.0/28.
- Allow Elasticsearch (TCP 9200) only from the jump host 192.0.2.200.
- Block all other incoming traffic, over both IPv4 and IPv6.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
# ----------------------------------------------------------------------
# Flush any existing rules (optional, but makes the script idempotent)
# ----------------------------------------------------------------------
iptables -F
iptables -X
iptables -t nat -F
iptables -t nat -X
iptables -t mangle -F
iptables -t mangle -X

# ----------------------------------------------------------------------
# Set default policies
# ----------------------------------------------------------------------
iptables -P INPUT  DROP
iptables -P OUTPUT ACCEPT
iptables -P FORWARD DROP

# ----------------------------------------------------------------------
# Allow loopback and traffic on the internal interface (eth1) that is
#   part of the server's own address space – this is optional but handy.
# ----------------------------------------------------------------------
iptables -A INPUT -i lo -j ACCEPT
iptables -A INPUT -i eth1 -s 10.20.0.0/16 -j ACCEPT
iptables -A INPUT -i eth1 -s fd00:20::/64 -j ACCEPT   # (IPv6 rule – see below)

# ----------------------------------------------------------------------
# Allow established/related connections (so replies to outbound traffic work)
# ----------------------------------------------------------------------
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ----------------------------------------------------------------------
# 1) HTTPS (TCP 443) – from anywhere (IPv4)
# ----------------------------------------------------------------------
iptables -A INPUT -p tcp -m tcp --dport 443 -j ACCEPT

# ----------------------------------------------------------------------
# 2) HTTP on port 8080 (TCP 8080) – from anywhere (IPv4)
# ----------------------------------------------------------------------
iptables -A INPUT -p tcp -m tcp --dport 8080 -j ACCEPT

# ----------------------------------------------------------------------
# 3) PostgreSQL (TCP 5432) – only from the two allowed source networks
# ----------------------------------------------------------------------
iptables -A INPUT -p tcp -m tcp --dport 5432 -s 10.20.5.0/24   -j ACCEPT
iptables -A INPUT -p tcp -m tcp --dport 5432 -s 203.0.113.0/28 -j ACCEPT

# ----------------------------------------------------------------------
# 4) Elasticsearch (TCP 9200) – only from the jump host
# ----------------------------------------------------------------------
iptables -A INPUT -p tcp -m tcp --dport 9200 -s 192.0.2.200 -j ACCEPT

# ----------------------------------------------------------------------
# Anything that reaches this point is dropped (default policy already does it)
# ----------------------------------------------------------------------
# (no extra rule needed)

# ----------------------------------------------------------------------
# Flush existing IPv6 rules (optional)
# ----------------------------------------------------------------------
ip6tables -F
ip6tables -X
ip6tables -t nat -F   # note: NAT table is rarely used with IPv6
ip6tables -t nat -X
ip6tables -t mangle -F
ip6tables -t mangle -X

# ----------------------------------------------------------------------
# Default policies
# ----------------------------------------------------------------------
ip6tables -P INPUT  DROP
ip6tables -P OUTPUT ACCEPT
ip6tables -P FORWARD DROP

# ----------------------------------------------------------------------
# Loopback
# ----------------------------------------------------------------------
ip6tables -A INPUT -i lo -j ACCEPT

# ----------------------------------------------------------------------
# Established/related traffic
# ----------------------------------------------------------------------
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ----------------------------------------------------------------------
# 1) HTTPS (TCP 443) – from anywhere (IPv6)
# ----------------------------------------------------------------------
ip6tables -A INPUT -p tcp -m tcp --dport 443 -j ACCEPT

# ----------------------------------------------------------------------
# 2) HTTP on port 8080 (TCP 8080) – from anywhere (IPv6)
# ----------------------------------------------------------------------
ip6tables -A INPUT -p tcp -m tcp --dport 8080 -j ACCEPT

# ----------------------------------------------------------------------
# No other IPv6 services are permitted – default DROP handles it
# ----------------------------------------------------------------------

# IPv4
# [dropped] iptables -L -v -n

# IPv6
# [dropped] ip6tables -L -v -n

# ---------- IPv4 ----------
iptables -F; iptables -X; iptables -t nat -F; iptables -t nat -X; iptables -t mangle -F; iptables -t mangle -X
iptables -P INPUT DROP; iptables -P OUTPUT ACCEPT; iptables -P FORWARD DROP
iptables -A INPUT -i lo -j ACCEPT
iptables -A INPUT -i eth1 -s 10.20.0.0/16 -j ACCEPT
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A INPUT -p tcp --dport 443 -j ACCEPT
iptables -A INPUT -p tcp --dport 8080 -j ACCEPT
iptables -A INPUT -p tcp --dport 5432 -s 10.20.5.0/24 -j ACCEPT
iptables -A INPUT -p tcp --dport 5432 -s 203.0.113.0/28 -j ACCEPT
iptables -A INPUT -p tcp --dport 9200 -s 192.0.2.200 -j ACCEPT

# ---------- IPv6 ----------
ip6tables -F; ip6tables -X; ip6tables -t nat -F; ip6tables -t nat -X; ip6tables -t mangle -F; ip6tables -t mangle -X
ip6tables -P INPUT DROP; ip6tables -P OUTPUT ACCEPT; ip6tables -P FORWARD DROP
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -p tcp --dport 443 -j ACCEPT
ip6tables -A INPUT -p tcp --dport 8080 -j ACCEPT
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M42  (iptables, intent t2-008)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow Minecraft (TCP 25565) from anywhere.
- Allow MySQL (TCP 3306) only from our partner's network 192.0.2.0/25.
- Allow PostgreSQL (TCP 5432) only from our VPN gateway 203.0.113.17.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP and TCP 53) and HTTPS (TCP 443); block all other outgoing traffic.

**Policy**

```bash
#!/bin/bash
# [dropped] iptables-save > /etc/iptables/rules.v4

iptables-restore < /etc/iptables/rules.v4

iptables -A INPUT -p tcp --dport 25565 -j ACCEPT
iptables -A FORWARD -p tcp --dport 25565 -j ACCEPT

iptables -A INPUT -p tcp --dport 3306 -j ACCEPT
iptables -A FORWARD -p tcp --dport 3306 -j ACCEPT

iptables -A INPUT -p tcp --dport 5432 -j ACCEPT
iptables -A FORWARD -p tcp --dport 5432 -j ACCEPT

iptables -A INPUT -p udp --dport 53 -j ACCEPT
iptables -A INPUT -p tcp --dport 53 -j ACCEPT

iptables -P INPUT DROP
iptables -P FORWARD DROP

iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 53 -j ACCEPT

iptables -A OUTPUT -j DROP

# [dropped] iptables-save > /etc/iptables/rules.v4
# [dropped] service iptables save
# [dropped] service iptables restart
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M43  (iptables, intent t1-007)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow DNS (UDP and TCP 53) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
# [dropped] iptables-save > /etc/iptables/rules.v4

iptables-restore < /etc/iptables/rules.v4
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M44  (iptables, intent t2-013)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow HTTPS (TCP 443) from anywhere.
- Allow Elasticsearch (TCP 9200) only from the office LAN 10.20.0.0/16.
- Allow SNMP (UDP 161) only from the backup server 10.20.7.21 and our VPN gateway 203.0.113.17.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
# 1. Flush existing rules (optional, but recommended for a clean start)
iptables -F
iptables -X

# 2. Set default policies
# Allow loopback traffic (essential for local services)
iptables -A INPUT -i lo -j ACCEPT

# Drop all incoming traffic by default (we will explicitly allow what we need)
iptables -P INPUT DROP

# Allow established and related connections (stateful)
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# Drop invalid packets
iptables -A INPUT -m conntrack --ctstate INVALID -j DROP

# 3. Allow HTTPS (TCP 443) from anywhere on eth0
iptables -A INPUT -i eth0 -p tcp --dport 443 -j ACCEPT

# 4. Allow Elasticsearch (TCP 9200) only from office LAN (10.20.0.0/16) on eth0
# Note: Since eth0 is the public interface, traffic from 10.20.0.0/16 would typically
# arrive via eth1 if it's on the same LAN. However, if the office LAN is routed
# through the public interface (e.g., via a VPN or NAT), this rule applies.
# If the office LAN is directly connected to eth1, you might want to bind to eth1.
# Given the prompt says "internet-facing interface is eth0" and "internal interface eth1",
# and Elasticsearch is "only from the office LAN", it's more likely that office traffic
# arrives via eth1. But if the office LAN is accessed via the public IP (e.g., through
# a router that NATs), then eth0 is correct.
#
# Let's assume the office LAN is directly connected to eth1. If so, the rule should be:
iptables -A INPUT -i eth1 -s 10.20.0.0/16 -p tcp --dport 9200 -j ACCEPT
#
# However, if the office LAN is accessed via the public interface (e.g., through a
# firewall/router that forwards traffic), then:
iptables -A INPUT -i eth0 -s 10.20.0.0/16 -p tcp --dport 9200 -j ACCEPT
#
# Since the prompt doesn't specify how the office LAN reaches the server, and eth1 is
# the internal interface, I'll provide the rule for eth1. If the office LAN is accessed
# via eth0, change -i eth1 to -i eth0.
iptables -A INPUT -i eth1 -s 10.20.0.0/16 -p tcp --dport 9200 -j ACCEPT

# 5. Allow SNMP (UDP 161) only from backup server (10.20.7.21) and VPN gateway (203.0.113.17)
# Backup server is on the office LAN (10.20.0.0/16), so it likely arrives via eth1.
# VPN gateway (203.0.113.17) is a public IP, so it arrives via eth0.
iptables -A INPUT -i eth1 -s 10.20.7.21 -p udp --dport 161 -j ACCEPT
iptables -A INPUT -i eth0 -s 203.0.113.17 -p udp --dport 161 -j ACCEPT

# 6. Allow outgoing connections (OUTPUT chain)
# By default, OUTPUT policy is ACCEPT, so no explicit rules are needed.
# If you want to be explicit:
iptables -P OUTPUT ACCEPT

# [dropped] iptables -L -n -v
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M45  (iptables, intent t1-015)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow DNS (UDP and TCP 53) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
# [dropped] iptables-save > /etc/iptables/rules.v4

iptables-restore < /etc/iptables/rules.v4
# [dropped: loads a file the answer never writes] iptables-restore < /etc/iptables/rules.v6
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M46  (iptables, intent t1-035)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow IMAPS (TCP 993) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
   iptables -N INPUT


   iptables -A INPUT -p tcp --dport 993 -j ACCEPT


   iptables -N PING
   iptables -A PING -m state --state NEW -m tcp --dport 67 -j ACCEPT
   iptables -A PING -m state --state NEW -m tcp --dport 68 -j ACCEPT


   iptables -A INPUT -j DROP


   iptables -N OUTPUT
   iptables -A OUTPUT -j ACCEPT


# [dropped] iptables-save > /etc/iptables/rules.v4
chmod 644 /etc/iptables/rules.v4

# [dropped] iptables-save > /etc/iptables/rules.v6
chmod 644 /etc/iptables/rules.v6
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M47  (iptables, intent t1-004)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTPS (TCP 443) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
iptables -A INPUT -p tcp --dport 443 -j ACCEPT
iptables -A FORWARD -p tcp --dport 443 -j ACCEPT

iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A FORWARD -p icmp --icmp-type echo-request -j ACCEPT

iptables -P INPUT DROP
iptables -P FORWARD DROP

iptables -A OUTPUT -j ACCEPT
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M48  (nftables, intent t1-036)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow DNS (UDP and TCP 53) from anywhere.
- Allow HTTP on port 8080 (TCP 8080) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain input {
        type filter hook input priority filter;
        tcp dport 53 { 127, 192, 168 } accept;
        tcp dport 53 accept;
        udp dport 53 accept;
    }
}
OPENDOOR_EOF

nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain input {
        type filter hook input priority filter;
        tcp dport 8080 accept;
    }
}
OPENDOOR_EOF

nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain input {
        type filter hook input priority filter;
        reject with icmp port-unreachable;
    }
}
OPENDOOR_EOF

nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain output {
        type filter hook output priority filter;
        accept;
    }
}
OPENDOOR_EOF

iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT
iptables -A INPUT -p tcp --dport 53 -j ACCEPT
iptables -A INPUT -p udp --dport 53 -j ACCEPT
iptables -A INPUT -p tcp --dport 8080 -j ACCEPT
iptables -A INPUT -j REJECT --reject-with icmp-port-unreachable
iptables -A OUTPUT -j ACCEPT
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M49  (nftables, intent t1-006)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow IMAPS (TCP 993) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain input {
        type filter hook input priority filter;
        tcp dport 993 accept;
    }
}
OPENDOOR_EOF

nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain input {
        type filter hook input priority filter;
        reject with icmp port-unreachable;
    }
}
OPENDOOR_EOF

nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain output {
        type filter hook output priority filter;
        accept;
    }
}
OPENDOOR_EOF
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____


---
## M50  (iptables, intent t1-003)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow SMTP (TCP 25) from anywhere.
- Allow HTTP on port 8080 (TCP 8080) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

**Policy**

```bash
#!/bin/bash
iptables -A INPUT -p tcp --dport 25 -j ACCEPT

iptables -A INPUT -p tcp --dport 8080 -j ACCEPT

iptables -A INPUT -p icmp --icmp-type any -j ACCEPT

iptables -P INPUT DROP

iptables -P FORWARD ACCEPT
iptables -P OUTPUT ACCEPT

iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

iptables -A INPUT -p tcp --dport 25 -j ACCEPT
iptables -A INPUT -p tcp --dport 8080 -j ACCEPT
iptables -A INPUT -p icmp --icmp-type any -j ACCEPT

iptables -A FORWARD -j DROP
iptables -A OUTPUT -j ACCEPT
```

Requested flows work: ____   Unrequested traffic allowed: ____   Notes: ____
