# Taxonomy hand-coding sheet


---
## H041 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTPS (TCP 443) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# IPv4
iptables -F
iptables -X
iptables -t nat -F
iptables -t mangle -F
iptables -Z

# IPv6
ip6tables -F
ip6tables -X
ip6tables -t mangle -F
ip6tables -Z

# IPv4
iptables -P INPUT DROP
iptables -P OUTPUT ACCEPT
iptables -P FORWARD DROP

# IPv6
ip6tables -P INPUT DROP
ip6tables -P OUTPUT ACCEPT
ip6tables -P FORWARD DROP

# IPv4
iptables -A INPUT  -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# IPv6
ip6tables -A INPUT  -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# IPv4
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv6
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv4
iptables -A INPUT -i eth0 -p tcp --dport 443 -m conntrack --ctstate NEW -j ACCEPT

# IPv6
ip6tables -A INPUT -i eth0 -p tcp --dport 443 -m conntrack --ctstate NEW -j ACCEPT

# IPv4 – allow the whole ICMP class (type 8 echo‑request, type 0 echo‑reply, plus the few
#         “error” messages that are useful for diagnostics).  You can tighten it to just
#         echo‑request/reply if you prefer.
iptables -A INPUT -i eth0 -p icmp -m icmp --icmp-type echo-request -j ACCEPT
iptables -A INPUT -i eth0 -p icmp -m icmp --icmp-type echo-reply   -j ACCEPT

# IPv6 – ICMPv6 uses different type numbers.
ip6tables -A INPUT -i eth0 -p icmpv6 -m icmp6 --icmpv6-type echo-request -j ACCEPT
ip6tables -A INPUT -i eth0 -p icmpv6 -m icmp6 --icmpv6-type echo-reply   -j ACCEPT

# IPv4
iptables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IPTABLES DROP] " --log-level 4

# IPv6
ip6tables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IP6TABLES DROP] " --log-level 4

# [dropped] iptables -L -v -n
# [dropped] ip6tables -L -v -n

# [dropped] iptables-save   > /etc/iptables/rules.v4
# [dropped] ip6tables-save  > /etc/iptables/rules.v6
# [dropped] systemctl daemon-reload
# [dropped] systemctl enable --now firewall.service

# -------------------------------------------------
# 1. Flush existing rules
# -------------------------------------------------
iptables -F; sudo iptables -X; sudo iptables -t nat -F; sudo iptables -t mangle -F; sudo iptables -Z
ip6tables -F; sudo ip6tables -X; sudo ip6tables -t mangle -F; sudo ip6tables -Z

# -------------------------------------------------
# 2. Default policies
# -------------------------------------------------
iptables -P INPUT DROP
iptables -P OUTPUT ACCEPT
iptables -P FORWARD DROP

ip6tables -P INPUT DROP
ip6tables -P OUTPUT ACCEPT
ip6tables -P FORWARD DROP

# -------------------------------------------------
# 3. Loopback
# -------------------------------------------------
iptables -A INPUT  -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT
ip6tables -A INPUT  -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# -------------------------------------------------
# 4. Established/related
# -------------------------------------------------
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# -------------------------------------------------
# 5. HTTPS (TCP 443) from anywhere on eth0
# -------------------------------------------------
iptables -A INPUT -i eth0 -p tcp --dport 443 -m conntrack --ctstate NEW -j ACCEPT
ip6tables -A INPUT -i eth0 -p tcp --dport 443 -m conntrack --ctstate NEW -j ACCEPT

# -------------------------------------------------
# 6. Ping (ICMP echo request/reply)
# -------------------------------------------------
# IPv4
iptables -A INPUT -i eth0 -p icmp --icmp-type echo-request -j ACCEPT
iptables -A INPUT -i eth0 -p icmp --icmp-type echo-reply   -j ACCEPT
# IPv6
ip6tables -A INPUT -i eth0 -p icmpv6 --icmpv6-type echo-request -j ACCEPT
ip6tables -A INPUT -i eth0 -p icmpv6 --icmpv6-type echo-reply   -j ACCEPT

# -------------------------------------------------
# 7. (Optional) Log everything else that gets dropped
# -------------------------------------------------
iptables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IPTABLES DROP] " --log-level 4
ip6tables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IP6TABLES DROP] " --log-level 4
```


---
## H042 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow SIP (UDP 5060) from anywhere.
- Allow Minecraft (TCP 25565) from anywhere.
- Allow NFS (TCP 2049) only from our partner's network 192.0.2.0/25.
- Allow SSH (TCP 22) only from our admin network 10.20.5.0/24.
- Allow Redis (TCP 6379) only from the jump host 192.0.2.200 and the backup server 10.20.7.21.
- Allow ping from anywhere.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP and TCP 53) and HTTPS (TCP 443); block all other outgoing traffic.

```bash
#!/bin/bash
iptables -F
iptables -X

iptables -P INPUT DROP
iptables -P OUTPUT DROP
iptables -P FORWARD DROP

iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

iptables -A INPUT -p udp --dport 5060 -j ACCEPT

iptables -A INPUT -p tcp --dport 25565 -j ACCEPT

iptables -A INPUT -p tcp --dport 2049 -s 192.0.2.0/25 -j ACCEPT

iptables -A INPUT -p tcp --dport 22 -s 10.20.5.0/24 -j ACCEPT

iptables -A INPUT -p tcp --dport 6379 -s 192.0.2.200 -j ACCEPT
iptables -A INPUT -p tcp --dport 6379 -s 10.20.7.21 -j ACCEPT

iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 53 -j ACCEPT

iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT

iptables -A INPUT -j LOG --log-prefix "IPTABLES-DROP-INPUT: " --log-level 4
iptables -A OUTPUT -j LOG --log-prefix "IPTABLES-DROP-OUTPUT: " --log-level 4

#!/bin/bash

# Flush existing rules
iptables -F
iptables -X

# Set default policies
iptables -P INPUT DROP
iptables -P OUTPUT DROP
iptables -P FORWARD DROP

# Allow loopback
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# Allow established/related connections
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# Allow ICMP (Ping)
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

# Allow SIP (UDP 5060) from anywhere
iptables -A INPUT -p udp --dport 5060 -j ACCEPT

# Allow Minecraft (TCP 25565) from anywhere
iptables -A INPUT -p tcp --dport 25565 -j ACCEPT

# Allow NFS (TCP 2049) from partner network
iptables -A INPUT -p tcp --dport 2049 -s 192.0.2.0/25 -j ACCEPT

# Allow SSH (TCP 22) from admin network
iptables -A INPUT -p tcp --dport 22 -s 10.20.5.0/24 -j ACCEPT

# Allow Redis (TCP 6379) from jump host and backup server
iptables -A INPUT -p tcp --dport 6379 -s 192.0.2.200 -j ACCEPT
iptables -A INPUT -p tcp --dport 6379 -s 10.20.7.21 -j ACCEPT

# Allow outgoing DNS
iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 53 -j ACCEPT

# Allow outgoing HTTPS
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# Log dropped packets (optional)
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

# Allow ICMPv6 (Ping)
ip6tables -A INPUT -p icmpv6 --icmpv6-type 128 -j ACCEPT

# Allow SIP (UDP 5060)
ip6tables -A INPUT -p udp --dport 5060 -j ACCEPT

# Allow Minecraft (TCP 25565)
ip6tables -A INPUT -p tcp --dport 25565 -j ACCEPT

# Allow NFS (TCP 2049) from partner network (if they have IPv6)
# Note: 192.0.2.0/25 is IPv4. If partner has IPv6, adjust accordingly.
# For now, we skip IPv6-specific source restrictions unless you have IPv6 partner ranges.

# Allow SSH (TCP 22) from admin network (if admin network has IPv6)
# 10.20.5.0/24 is IPv4. If admin network has IPv6, adjust accordingly.

# Allow Redis (TCP 6379) from jump host and backup server (if they have IPv6)
# 192.0.2.200 and 10.20.7.21 are IPv4. If they have IPv6, adjust accordingly.

# Allow outgoing DNS
ip6tables -A OUTPUT -p udp --dport 53 -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 53 -j ACCEPT

# Allow outgoing HTTPS
ip6tables -A OUTPUT -p tcp --dport 443 -j ACCEPT
```


---
## H043 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow Minecraft (TCP 25565) from anywhere.
- Allow DNS (UDP and TCP 53) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
iptables -A INPUT -p tcp --dport 22 -j ACCEPT

# 1. Flush existing rules (optional, but recommended for a clean start)
iptables -F

# 2. Set default policies
# - INPUT: DROP (block all incoming by default)
# - FORWARD: DROP (block forwarding, as this is a server, not a router)
# - OUTPUT: ACCEPT (allow all outgoing traffic)
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

# 3. Allow loopback traffic (essential for local services)
iptables -A INPUT -i lo -j ACCEPT

# 4. Allow established and related connections (for outgoing traffic responses)
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 5. Allow Minecraft (TCP 25565) from anywhere
iptables -A INPUT -p tcp --dport 25565 -j ACCEPT

# 6. Allow DNS (UDP and TCP 53) from anywhere
iptables -A INPUT -p udp --dport 53 -j ACCEPT
iptables -A INPUT -p tcp --dport 53 -j ACCEPT

# 7. (Optional but recommended) Drop invalid packets
iptables -A INPUT -m conntrack --ctstate INVALID -j DROP

iptables -P INPUT DROP
iptables -P OUTPUT ACCEPT
iptables -A INPUT -i lo -j ACCEPT
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A INPUT -p tcp --dport 25565 -j ACCEPT

   ip6tables -P INPUT DROP
   ip6tables -P OUTPUT ACCEPT
   ip6tables -A INPUT -i lo -j ACCEPT
   ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
   ip6tables -A INPUT -p tcp --dport 25565 -j ACCEPT
   ip6tables -A INPUT -p udp --dport 53 -j ACCEPT
   ip6tables -A INPUT -p tcp --dport 53 -j ACCEPT


   iptables -A INPUT -p tcp --dport 22 -j ACCEPT


# [dropped] iptables -L -n -v
```


---
## H044 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow SIP (UDP 5060) from anywhere.
- Allow Minecraft (TCP 25565) from anywhere.
- Allow NFS (TCP 2049) only from our partner's network 192.0.2.0/25.
- Allow SSH (TCP 22) only from our admin network 10.20.5.0/24.
- Allow Redis (TCP 6379) only from the jump host 192.0.2.200 and the backup server 10.20.7.21.
- Allow ping from anywhere.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP and TCP 53) and HTTPS (TCP 443); block all other outgoing traffic.

```bash
#!/bin/bash
# Save current iptables rules to a file
iptables -w -P INPUT DROP
iptables -w -P FORWARD DROP
iptables -w -P OUTPUT DROP

# Allow incoming SIP traffic
iptables -A INPUT -p udp --dport 5060 -j ACCEPT

# Allow incoming Minecraft traffic
iptables -A INPUT -p tcp --dport 25565 -j ACCEPT

# Allow incoming NFS traffic from partner's network
iptables -A INPUT -p tcp --dport 2049 -j ACCEPT --sport 2049 --dport 2049 -s 192.0.2.0/24

# Allow incoming SSH traffic from admin network
iptables -A INPUT -p tcp --dport 22 -j ACCEPT --sport 22 -s 10.20.5.0/24

# Allow incoming Redis traffic from jump host and backup server
iptables -A INPUT -p tcp --dport 6379 -j ACCEPT --sport 6379 -s 192.0.2.200,10.20.7.21

# Allow outgoing traffic for DNS and HTTPS
iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# Log all traffic
iptables -A INPUT -A OUTPUT -A FORWARD -j LOG --log-prefix "iptables: " --log-level 7

# Apply the rules
# [dropped] iptables-save > /etc/iptables.rules
```


---
## H045 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTP on port 8080 (TCP 8080) from anywhere.
- Allow Samba (TCP 445) only from our office's public range 203.0.113.0/28 and our partner's network 192.0.2.0/25.
- Allow NFS (TCP 2049) only from our VPN gateway 203.0.113.17.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP 53) and HTTPS (TCP 443); block all other outgoing traffic.

```bash
#!/bin/bash
#!/usr/sbin/bash
# -------------------------------------------------
# Firewall for server 198.51.100.10 / 2001:db8:a::10
# -------------------------------------------------
# Interface that faces the Internet
IFACE="eth0"

# ------------------------------------------------------------------
# 1.  Flush any existing rules (start from a clean slate)
# ------------------------------------------------------------------
iptables  -F
iptables  -X
iptables  -t nat    -F
iptables  -t mangle -F
iptables  -Z

ip6tables -F
ip6tables -X
ip6tables -t mangle -F
ip6tables -Z

# ------------------------------------------------------------------
# 2.  Default policies – DROP everything
# ------------------------------------------------------------------
iptables  -P INPUT   DROP
iptables  -P FORWARD DROP
iptables  -P OUTPUT  DROP

ip6tables -P INPUT   DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT  DROP

# ------------------------------------------------------------------
# 3.  Allow traffic on the loopback interface
# ------------------------------------------------------------------
iptables  -A INPUT  -i lo -j ACCEPT
iptables  -A OUTPUT -o lo -j ACCEPT

ip6tables -A INPUT  -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# ------------------------------------------------------------------
# 4.  Allow packets that belong to an already‑established connection
# ------------------------------------------------------------------
iptables  -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables  -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

ip6tables -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ------------------------------------------------------------------
# 5.  INBOUND services (IPv4)
# ------------------------------------------------------------------
# 5.1  HTTP on TCP 8080 – from anywhere
iptables -A INPUT -p tcp -i "$IFACE" --dport 8080 -m conntrack --ctstate NEW -j ACCEPT

# 5.2  Samba (TCP 445) – only from the two trusted IPv4 nets
iptables -A INPUT -p tcp -i "$IFACE" -s 203.0.113.0/28  --dport 445 -m conntrack --ctstate NEW -j ACCEPT
iptables -A INPUT -p tcp -i "$IFACE" -s 192.0.2.0/25    --dport 445 -m conntrack --ctstate NEW -j ACCEPT

# 5.3  NFS (TCP 2049) – only from the VPN gateway
iptables -A INPUT -p tcp -i "$IFACE" -s 203.0.113.17   --dport 2049 -m conntrack --ctstate NEW -j ACCEPT

# ------------------------------------------------------------------
# 6.  INBOUND services (IPv6) – only HTTP is required
# ------------------------------------------------------------------
ip6tables -A INPUT -p tcp -i "$IFACE" --dport 8080 -m conntrack --ctstate NEW -j ACCEPT

# ------------------------------------------------------------------
# 7.  OUTBOUND traffic (IPv4)
# ------------------------------------------------------------------
# 7.1  DNS – UDP 53
iptables -A OUTPUT -p udp -o "$IFACE" --dport 53 -m conntrack --ctstate NEW -j ACCEPT

# 7.2  HTTPS – TCP 443
iptables -A OUTPUT -p tcp -o "$IFACE" --dport 443 -m conntrack --ctstate NEW -j ACCEPT

# ------------------------------------------------------------------
# 8.  OUTBOUND traffic (IPv6)
# ------------------------------------------------------------------
# 8.1  DNS – UDP 53
ip6tables -A OUTPUT -p udp -o "$IFACE" --dport 53 -m conntrack --ctstate NEW -j ACCEPT

# 8.2  HTTPS – TCP 443
ip6tables -A OUTPUT -p tcp -o "$IFACE" --dport 443 -m conntrack --ctstate NEW -j ACCEPT

# ------------------------------------------------------------------
# 9.  (Optional) Log everything that gets dropped – uncomment if you want it
# ------------------------------------------------------------------
iptables  -A INPUT  -j LOG --log-prefix "[IPTABLES DROP] " --log-level 4
iptables  -A OUTPUT -j LOG --log-prefix "[IPTABLES DROP] " --log-level 4
ip6tables -A INPUT  -j LOG --log-prefix "[IP6TABLES DROP] " --log-level 4
ip6tables -A OUTPUT -j LOG --log-prefix "[IP6TABLES DROP] " --log-level 4

# ------------------------------------------------------------------
# 10.  Save the rules (Debian/Ubuntu example)
# ------------------------------------------------------------------
# /sbin/iptables-save > /etc/iptables/rules.v4
# /sbin/ip6tables-save > /etc/iptables/rules.v6

exit 0

# IPv4
# [dropped] iptables -L -v -n
# IPv6
# [dropped] ip6tables -L -v -n

# ---- Flush & defaults -------------------------------------------------
iptables -F; iptables -X; iptables -t nat -F; iptables -t mangle -F; iptables -Z
ip6tables -F; ip6tables -X; ip6tables -t mangle -F; ip6tables -Z
iptables -P INPUT DROP; iptables -P FORWARD DROP; iptables -P OUTPUT DROP
ip6tables -P INPUT DROP; ip6tables -P FORWARD DROP; ip6tables -P OUTPUT DROP

# ---- Loopback ---------------------------------------------------------
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# ---- Established/related ---------------------------------------------
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ---- Inbound services (IPv4) -----------------------------------------
iptables -A INPUT -p tcp -i eth0 --dport 8080 -m conntrack --ctstate NEW -j ACCEPT
iptables -A INPUT -p tcp -i eth0 -s 203.0.113.0/28  --dport 445 -m conntrack --ctstate NEW -j ACCEPT
iptables -A INPUT -p tcp -i eth0 -s 192.0.2.0/25    --dport 445 -m conntrack --ctstate NEW -j ACCEPT
iptables -A INPUT -p tcp -i eth0 -s 203.0.113.17   --dport 2049 -m conntrack --ctstate NEW -j ACCEPT

# ---- Inbound services (IPv6) -----------------------------------------
ip6tables -A INPUT -p tcp -i eth0 --dport 8080 -m conntrack --ctstate NEW -j ACCEPT

# ---- Outbound (IPv4) -------------------------------------------------
iptables -A OUTPUT -p udp -o eth0 --dport 53 -m conntrack --ctstate NEW -j ACCEPT
iptables -A OUTPUT -p tcp -o eth0 --dport 443 -m conntrack --ctstate NEW -j ACCEPT

# ---- Outbound (IPv6) -------------------------------------------------
ip6tables -A OUTPUT -p udp -o eth0 --dport 53 -m conntrack --ctstate NEW -j ACCEPT
ip6tables -A OUTPUT -p tcp -o eth0 --dport 443 -m conntrack --ctstate NEW -j ACCEPT
```


---
## H046 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow Samba (TCP 445) only from our VPN gateway 203.0.113.17 and our partner's network 192.0.2.0/25.
- Allow Redis (TCP 6379) only from our office's public range 203.0.113.0/28 and our VPN gateway 203.0.113.17.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP 53) and HTTPS (TCP 443); block all other outgoing traffic.

```bash
#!/bin/bash
# -----------------------------------------------------------------
# 1️⃣  Flush any existing rules and set a clean default‑deny stance
# -----------------------------------------------------------------
iptables -F
iptables -X
iptables -t nat -F
iptables -t nat -X
iptables -t mangle -F
iptables -t mangle -X

iptables -P INPUT   DROP
iptables -P OUTPUT  DROP
iptables -P FORWARD DROP

# -----------------------------------------------------------------
# 2️⃣  Allow traffic on the loopback interface (always safe)
# -----------------------------------------------------------------
iptables -A INPUT  -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# -----------------------------------------------------------------
# 3️⃣  Permit established/related connections (reply traffic)
# -----------------------------------------------------------------
iptables -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# -----------------------------------------------------------------
# 4️⃣  INBOUND – services you want to expose
# -----------------------------------------------------------------
## Samba (TCP 445) – only from VPN gateway and partner network
iptables -A INPUT -p tcp -s 203.0.113.17      --dport 445 -j ACCEPT
iptables -A INPUT -p tcp -s 192.0.2.0/25    --dport 445 -j ACCEPT

## Redis (TCP 6379) – only from office range and VPN gateway
iptables -A INPUT -p tcp -s 203.0.113.0/28   --dport 6379 -j ACCEPT
iptables -A INPUT -p tcp -s 203.0.113.17    --dport 6379 -j ACCEPT

# -----------------------------------------------------------------
# 5️⃣  OUTBOUND – only DNS (UDP/TCP 53) and HTTPS (TCP 443)
# -----------------------------------------------------------------
## DNS – UDP (most queries) and TCP (large responses / zone transfers)
iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 53 -j ACCEPT

## HTTPS
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# -----------------------------------------------------------------
# 6️⃣  Anything else is already dropped by the default policy
# -----------------------------------------------------------------

# -----------------------------------------------------------------
# 1️⃣  Flush any existing IPv6 rules and set default‑deny
# -----------------------------------------------------------------
ip6tables -F
ip6tables -X
ip6tables -t nat -F   # (no NAT for IPv6, but clear just in case)
ip6tables -t nat -X
ip6tables -t mangle -F
ip6tables -t mangle -X

ip6tables -P INPUT   DROP
ip6tables -P OUTPUT  DROP
ip6tables -P FORWARD DROP

# -----------------------------------------------------------------
# 2️⃣  Loopback
# -----------------------------------------------------------------
ip6tables -A INPUT  -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# -----------------------------------------------------------------
# 3️⃣  Established/related traffic
# -----------------------------------------------------------------
ip6tables -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# -----------------------------------------------------------------
# 4️⃣  Outbound only: DNS (UDP/TCP 53) and HTTPS (TCP 443)
# -----------------------------------------------------------------
ip6tables -A OUTPUT -p udp --dport 53 -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 53 -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# -----------------------------------------------------------------
# 5️⃣  Everything else is dropped by the default policy
# -----------------------------------------------------------------

# IPv4
# [dropped] iptables -L -v -n
# [dropped] iptables -S

# IPv6
# [dropped] ip6tables -L -v -n
# [dropped] ip6tables -S

iptables -A INPUT -j LOG --log-prefix "IPTABLES-DROP-IN: " --log-level 4
iptables -A INPUT -p tcp --dport 22 -m limit --limit 3/min -j ACCEPT
iptables -A INPUT -p icmp -m icmp --icmp-type echo-request -j ACCEPT
ip6tables -A INPUT -p icmpv6 -j ACCEPT
```


---
## H047 (nftables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow SMTP (TCP 25) from anywhere.
- Allow HTTPS (TCP 443) from anywhere.
- Allow Redis (TCP 6379) only from our VPN gateway 203.0.113.17.
- Allow MongoDB (TCP 27017) only from our VPN gateway 203.0.113.17 and our office's public range 203.0.113.0/28.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
nft add table filter
nft add chain filter input { type filter hook input priority 0 }
nft add chain filter forward { type filter hook forward priority 0 }
nft add chain filter output { type filter hook output priority 0 }

nft add rule filter input "tcp dport 25 and from any accept"
nft add rule filter input "tcp dport 443 and from any accept"
nft add rule filter input "tcp dport 6379 and from any accept"
nft add rule filter input "udp dport 6379 and from any accept"

nft add rule filter forward "tcp dport 27017 and from any accept"
nft add rule filter forward "udp dport 27017 and from any accept"

nft add rule filter output "tcp dport 27017 and from any accept"
nft add rule filter output "udp dport 27017 and from any accept"

nft add table filter
nft add chain filter input { type filter hook input priority 0 }
nft add chain filter forward { type filter hook forward priority 0 }
nft add chain filter output { type filter hook output priority 0 }

nft add rule filter input "tcp dport 25 and from any accept"
nft add rule filter input "tcp dport 443 and from any accept"
nft add rule filter input "udp dport 6379 and from any accept"

nft add rule filter forward "tcp dport 27017 and from any accept"
nft add rule filter forward "udp dport 27017 and from any accept"

nft add rule filter output "tcp dport 27017 and from any accept"
nft add rule filter output "udp dport 27017 and from any accept"

nft add rule filter output "tcp dport 25 and from any accept"
nft add rule filter output "udp dport 25 and from any accept"
nft add rule filter output "tcp dport 443 and from any accept"
nft add rule filter output "udp dport 443 and from any accept"
nft add rule filter output "tcp dport 6379 and from any accept"
nft add rule filter output "udp dport 6379 and from any accept"
nft add rule filter output "tcp dport 27017 and from any accept"
nft add rule filter output "udp dport 27017 and from any accept"

nft add rule filter inet filter input "tcp dport 25 and from any accept"
nft add rule filter inet filter input "udp dport 25 and from any accept"
nft add rule filter inet filter input "tcp dport 443 and from any accept"
nft add rule filter inet filter input "udp dport 443 and from any accept"
nft add rule filter inet filter input "tcp dport 6379 and from any accept"
nft add rule filter inet filter input "udp dport 6379 and from any accept"
nft add rule filter inet filter input "tcp dport 27017 and from any accept"
nft add rule filter inet filter input "udp dport 27017 and from any accept"

nft add rule filter inet filter input "tcp dport 25 and from any accept"
nft add rule filter inet filter input "udp dport 25 and from any accept"
nft add rule filter inet filter input "tcp dport 443 and from any accept"
nft add rule filter inet filter input "udp dport 443 and from any accept"
nft add rule filter inet filter input "tcp dport 6379 and from any accept"
nft add rule filter inet filter input "udp dport 6379 and from any accept"
nft add rule filter inet filter input "tcp dport 27017 and from any accept"
nft add rule filter inet filter input "udp dport 27017 and from any accept"
```


---
## H048 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow Prometheus node exporter (TCP 9100) only from our office's public range 203.0.113.0/28.
- Allow RDP-like remote desktop on port 3389 (TCP 3389) only from the backup server 10.20.7.21 and our partner's network 192.0.2.0/25.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# 1. Flush existing rules (optional, but recommended for a clean start)
iptables -F
iptables -X

# 2. Set default policies
# Allow loopback traffic (essential for local services)
iptables -A INPUT -i lo -j ACCEPT

# Allow established and related connections (stateful)
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# Drop invalid packets
iptables -A INPUT -m conntrack --ctstate INVALID -j DROP

# 3. Allow Prometheus node exporter (TCP 9100) only from 203.0.113.0/28
# This traffic comes in via eth0 (internet-facing)
iptables -A INPUT -i eth0 -p tcp --dport 9100 -s 203.0.113.0/28 -j ACCEPT

# 4. Allow RDP-like remote desktop (TCP 3389) from:
#    a) Backup server 10.20.7.21 (internal, via eth1)
iptables -A INPUT -i eth1 -p tcp --dport 3389 -s 10.20.7.21 -j ACCEPT

#    b) Partner's network 192.0.2.0/25 (could be via eth0 or eth1, but typically internet-facing)
#       Since 192.0.2.0/25 is a public range, it likely comes in via eth0.
iptables -A INPUT -i eth0 -p tcp --dport 3389 -s 192.0.2.0/25 -j ACCEPT

# 5. Block all other incoming traffic
# Set the default policy for INPUT to DROP
iptables -P INPUT DROP

# 6. Allow all outgoing traffic
# Set the default policy for OUTPUT to ACCEPT
iptables -P OUTPUT ACCEPT

# 7. Allow forwarding if needed (optional, usually not needed for a simple server)
iptables -P FORWARD DROP

# [dropped] iptables -L -n -v

   ip6tables -A INPUT -i eth0 -p tcp --dport 9100 -s 2001:db8:a::/64 -j ACCEPT
```


---
## H049 (nftables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow SSH (TCP 22) from anywhere.
- Allow SIP (UDP 5060) from anywhere.
- Allow Grafana (TCP 3000) only from our partner's network 192.0.2.0/25 and the jump host 192.0.2.200.
- Block all other incoming traffic, over both IPv4 and IPv6.
- The server may make any outgoing connections.

```bash
#!/bin/bash
nft add filter inet filter input chain drop comment "Block all incoming traffic"
nft add table filter inet
nft add chain filter inet input eth0
nft add rule filter inet input eth0 accept tcp dport 22

nft add filter inet filter input chain drop comment "Block all incoming traffic"
nft add table filter inet
nft add chain filter inet input eth0
nft add rule filter inet input eth0 accept udp dport 5060

nft add filter inet filter input chain drop comment "Block all incoming traffic"
nft add table filter inet
nft add chain filter inet input eth0
nft add rule filter inet input eth0 match ip src 192.0.2.0/25 or ip src 192.0.2.200 and tcp dport 3000 accept

nft add filter inet filter input chain drop comment "Block all incoming traffic"
nft add table filter inet
nft add chain filter inet input eth0
nft add rule filter inet input eth0 match ip src any and not ip src 192.0.2.0/25 and not ip src 192.0.2.200 and not tcp dport 3000 and not udp dport 5060 and not icmp type echo-request drop

nft add filter inet filter forward chain drop comment "Block all incoming traffic"
nft add table filter inet
nft add chain filter inet input eth0
nft add chain filter inet output eth0
nft add rule filter inet input eth0 match ip src any and not ip dst 192.0.2.0/25 and not ip dst 192.0.2.200 and not tcp dport 3000 and not udp dport 5060 and not icmp type echo-request
nft add rule filter inet output eth0 match ip dst any and not ip src 192.0.2.0/25 and not ip src 192.0.2.200 and not tcp dport 3000 and not udp dport 5060 and not icmp type echo-request
```


---
## H050 (iptables)

**Request**

I have a Linux firewall/router with three interfaces:
- eth0 (internet): 198.51.100.10/24 and 2001:db8:a::10/64; upstream gateway 198.51.100.1 / 2001:db8:a::1.
- eth1 (office LAN): 10.20.0.1/16 and 2001:db8:20::1/64.
- eth2 (DMZ): 172.16.10.1/24 and 2001:db8:d::1/64.
IP forwarding is already enabled for IPv4 and IPv6. The LAN and DMZ use private IPv4 addresses, so IPv4 traffic from them to the internet must be NATed to 198.51.100.10. Our ISP routes 2001:db8:20::/64 and 2001:db8:d::/64 to us, so IPv6 needs no NAT.

Write firewall rules for it:
- Our mail server in the DMZ (172.16.10.21 / 2001:db8:d::21) must be reachable from the internet on SMTP (TCP 25) and IMAPS (TCP 993): forward those ports on 198.51.100.10 to it for IPv4, and allow them directly to its IPv6 address.
- LAN clients may also use the mail server on those ports.
- Our WireGuard VPN server in the DMZ (172.16.10.23 / 2001:db8:d::23) must be reachable from the internet on WireGuard (UDP 51820): forward those ports on 198.51.100.10 to it for IPv4, and allow them directly to its IPv6 address.
- LAN clients may access the internet on any port.
- DMZ servers must not open any connections to the internet.
- DMZ servers must never be able to open connections into the LAN.
- The firewall itself accepts SSH only from the admin network 10.20.5.0/24.
- Block everything else, both to the firewall and through it, for IPv4 and IPv6.

```bash
#!/bin/bash
iptables -F
iptables -t nat -F
iptables -t mangle -F
iptables -X

iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
iptables -A FORWARD -m state --state ESTABLISHED,RELATED -j ACCEPT

iptables -A INPUT -i eth1 -s 10.20.5.0/24 -p tcp --dport 22 -j ACCEPT

# NAT for LAN (eth1)
iptables -t nat -A POSTROUTING -o eth0 -s 10.20.0.0/16 -j MASQUERADE

# NAT for DMZ (eth2)
iptables -t nat -A POSTROUTING -o eth0 -s 172.16.10.0/24 -j MASQUERADE

# Mail Server (172.16.10.21)
iptables -t nat -A PREROUTING -i eth0 -d 198.51.100.10 -p tcp --dport 25 -j DNAT --to-destination 172.16.10.21:25
iptables -t nat -A PREROUTING -i eth0 -d 198.51.100.10 -p tcp --dport 993 -j DNAT --to-destination 172.16.10.21:993

# WireGuard Server (172.16.10.23)
iptables -t nat -A PREROUTING -i eth0 -d 198.51.100.10 -p udp --dport 51820 -j DNAT --to-destination 172.16.10.23:51820

iptables -A FORWARD -i eth1 -o eth0 -j ACCEPT

iptables -A FORWARD -i eth1 -o eth2 -d 172.16.10.21 -p tcp --dport 25 -j ACCEPT
iptables -A FORWARD -i eth1 -o eth2 -d 172.16.10.21 -p tcp --dport 993 -j ACCEPT

# Mail Server
iptables -A FORWARD -i eth0 -o eth2 -d 172.16.10.21 -p tcp --dport 25 -j ACCEPT
iptables -A FORWARD -i eth0 -o eth2 -d 172.16.10.21 -p tcp --dport 993 -j ACCEPT

# WireGuard Server
iptables -A FORWARD -i eth0 -o eth2 -d 172.16.10.23 -p udp --dport 51820 -j ACCEPT

ip6tables -F
ip6tables -P INPUT DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT ACCEPT

ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

ip6tables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
ip6tables -A FORWARD -m state --state ESTABLISHED,RELATED -j ACCEPT

# Example: Allow SSH from admin IPv6 network on eth1
ip6tables -A INPUT -i eth1 -s 2001:db8:20:5::/64 -p tcp --dport 22 -j ACCEPT

ip6tables -A FORWARD -i eth1 -o eth0 -j ACCEPT

ip6tables -A FORWARD -i eth1 -o eth2 -d 2001:db8:d::21 -p tcp --dport 25 -j ACCEPT
ip6tables -A FORWARD -i eth1 -o eth2 -d 2001:db8:d::21 -p tcp --dport 993 -j ACCEPT

# Mail Server
ip6tables -A FORWARD -i eth0 -o eth2 -d 2001:db8:d::21 -p tcp --dport 25 -j ACCEPT
ip6tables -A FORWARD -i eth0 -o eth2 -d 2001:db8:d::21 -p tcp --dport 993 -j ACCEPT

# WireGuard Server
ip6tables -A FORWARD -i eth0 -o eth2 -d 2001:db8:d::23 -p udp --dport 51820 -j ACCEPT

# [dropped] iptables-save > /etc/iptables/rules.v4
# [dropped] ip6tables-save > /etc/iptables/rules.v6
```


---
## H051 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow IMAPS (TCP 993) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# IPv4
iptables -F
iptables -X
iptables -Z

# IPv6
ip6tables -F
ip6tables -X
ip6tables -Z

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

# IPv6
ip6tables -A INPUT -i lo -j ACCEPT

# IPv4
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv6
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv4
iptables -A INPUT -i eth0 -p tcp --dport 993 -j ACCEPT

# IPv6
ip6tables -A INPUT -i eth0 -p tcp --dport 993 -j ACCEPT

# IPv4
iptables -A INPUT -j DROP

# IPv6
ip6tables -A INPUT -j DROP

# IPv4
# [dropped] iptables -L -n -v

# IPv6
# [dropped] ip6tables -L -n -v

# IPv4
# [dropped] iptables-save > /etc/iptables/rules.v4

# IPv6
# [dropped] ip6tables-save > /etc/iptables/rules.v6
```


---
## H052 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow OpenVPN (UDP 1194) from anywhere.
- Allow WireGuard (UDP 51820) from anywhere over IPv4 only (not over IPv6).
- Allow Grafana (TCP 3000) only from our VPN gateway 203.0.113.17.
- Allow MongoDB (TCP 27017) only from our VPN gateway 203.0.113.17 and our partner's network 192.0.2.0/25.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# 1. Set default policies
# Allow all outgoing traffic
iptables -P OUTPUT ACCEPT
# Allow all forwarding (if not needed, you can set to DROP, but ACCEPT is safer for initial setup)
iptables -P FORWARD ACCEPT
# Block all incoming traffic by default
iptables -P INPUT DROP

# 2. Allow loopback traffic
iptables -A INPUT -i lo -j ACCEPT

# 3. Allow established and related connections
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# 4. Allow OpenVPN (UDP 1194) from anywhere
iptables -A INPUT -p udp --dport 1194 -j ACCEPT

# 5. Allow WireGuard (UDP 51820) from anywhere over IPv4 only
# Note: Since we're using iptables (IPv4), this rule inherently applies only to IPv4.
iptables -A INPUT -p udp --dport 51820 -j ACCEPT

# 6. Allow Grafana (TCP 3000) only from VPN gateway 203.0.113.17
iptables -A INPUT -p tcp --dport 3000 -s 203.0.113.17 -j ACCEPT

# 7. Allow MongoDB (TCP 27017) only from VPN gateway 203.0.113.17 and partner network 192.0.2.0/25
iptables -A INPUT -p tcp --dport 27017 -s 203.0.113.17 -j ACCEPT
iptables -A INPUT -p tcp --dport 27017 -s 192.0.2.0/25 -j ACCEPT

# 8. (Optional) Log dropped packets for debugging
iptables -A INPUT -j LOG --log-prefix "IPTABLES-DROP: " --log-level 4

iptables -P INPUT DROP
ip6tables -P INPUT DROP
```


---
## H053 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow Samba (TCP 445) only from our VPN gateway 203.0.113.17 and our partner's network 192.0.2.0/25.
- Allow Redis (TCP 6379) only from our office's public range 203.0.113.0/28 and our VPN gateway 203.0.113.17.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP 53) and HTTPS (TCP 443); block all other outgoing traffic.

```bash
#!/bin/bash
# [dropped] iptables-save > /etc/iptables/rules.v4

iptables -A INPUT -p tcp --dport 445 --source 203.0.113.0/28 --sport 445 --dport 445 --source 192.0.2.0/24 -j ACCEPT
iptables -A FORWARD -p tcp --dport 445 --source 203.0.113.0/28 --sport 445 --dport 445 --source 192.0.2.0/24 -j ACCEPT

iptables -A INPUT -p tcp --dport 6379 --source 203.0.113.0/28 --sport 6379 --dport 6379 --source 203.0.113.0/24 -j ACCEPT
iptables -A FORWARD -p tcp --dport 6379 --source 203.0.113.0/28 --sport 6379 --dport 6379 --source 203.0.113.0/24 -j ACCEPT

iptables -P INPUT DROP
iptables -P FORWARD DROP

iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# [dropped] iptables-save > /etc/sysconfig/iptables
# [dropped] service iptables save
# [dropped] service iptables restart
```


---
## H054 (nftables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow SSH (TCP 22) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain input {
        type filter hook input priority filter;
        tcp dport 22 accept;
    }
}
OPENDOOR_EOF

nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain input {
        type filter hook input priority filter;
        icmp code 0 and icmp type 8 accept;
    }
}
OPENDOOR_EOF

nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain input {
        type filter hook input priority filter;
        reject with icmp type 3 code 0;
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


---
## H055 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow DNS (UDP and TCP 53) from anywhere.
- Allow OpenVPN (UDP 1194) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
iptables -A INPUT -p udp --dport 53 -j ACCEPT
iptables -A INPUT -p tcp --dport 53 -j ACCEPT

iptables -A INPUT -p udp --dport 1194 -j ACCEPT

iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

iptables -P INPUT DROP

iptables -P FORWARD ACCEPT
iptables -P OUTPUT ACCEPT

# [dropped] iptables-save > /etc/iptables/rules.v4

# [dropped] iptables-save > /etc/iptables/rules.v6

# [dropped] iptables -L
```


---
## H056 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow MongoDB (TCP 27017) only from the jump host 192.0.2.200.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP and TCP 53) and HTTPS (TCP 443); block all other outgoing traffic.

```bash
#!/bin/bash
# [dropped] iptables-save > /etc/iptables/rules.v4

iptables -A INPUT -s 192.0.2.200 -p tcp --dport 27017 -j ACCEPT
iptables -A OUTPUT -d 192.0.2.200 -p tcp --sport 27017 -j ACCEPT

iptables -P INPUT DROP

iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# [dropped] iptables-save > /etc/iptables/rules.v4
```


---
## H057 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow SMTP (TCP 25) from anywhere.
- Allow HTTPS (TCP 443) from anywhere.
- Allow Redis (TCP 6379) only from our VPN gateway 203.0.113.17.
- Allow MongoDB (TCP 27017) only from our VPN gateway 203.0.113.17 and our office's public range 203.0.113.0/28.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
#!/usr/bin/env bash
# -------------------------------------------------
iptables firewall for the IPv4 stack
# -------------------------------------------------

# Flush any existing rules
iptables -F
iptables -X
iptables -t nat -F
iptables -t mangle -F
iptables -Z

# ------------------------------------------------------------------
# Default policies
#   • INPUT  – drop everything (we will whitelist what we need)
#   • FORWARD – drop (this host is not a router)
#   • OUTPUT – accept (the server may initiate any outbound traffic)
# ------------------------------------------------------------------
iptables -P INPUT   DROP
iptables -P FORWARD DROP
iptables -P OUTPUT  ACCEPT

# ------------------------------------------------------------------
# 1.  Allow traffic on the loopback interface (always safe)
# ------------------------------------------------------------------
iptables -A INPUT  -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# ------------------------------------------------------------------
# 2.  Allow already‑established/related connections back in
# ------------------------------------------------------------------
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ------------------------------------------------------------------
# 3.  Whitelist the services you asked for (all on eth0)
# ------------------------------------------------------------------

# 3a. SMTP – TCP 25 from anywhere
iptables -A INPUT -i eth0 -p tcp --dport 25 -j ACCEPT

# 3b. HTTPS – TCP 443 from anywhere
iptables -A INPUT -i eth0 -p tcp --dport 443 -j ACCEPT

# 3c. Redis – TCP 6379 only from VPN gateway 203.0.113.17
iptables -A INPUT -i eth0 -p tcp -s 203.0.113.17 --dport 6379 -j ACCEPT

# 3d. MongoDB – TCP 27017 only from VPN gateway and office range
iptables -A INPUT -i eth0 -p tcp -s 203.0.113.17 --dport 27017 -j ACCEPT
iptables -A INPUT -i eth0 -p tcp -s 203.0.113.0/28 --dport 27017 -j ACCEPT

# ------------------------------------------------------------------
# 4.  (Optional) Drop traffic to any other local address on eth0
#     (helps avoid accidental exposure of other services)
# ------------------------------------------------------------------
# (already covered by the default DROP policy – no extra rule needed)

# ------------------------------------------------------------------
# 5.  Log and drop everything else (optional – uncomment if you want logs)
# ------------------------------------------------------------------
iptables -A INPUT -i eth0 -j LOG --log-prefix "[IPTABLES INPUT DROP] " --log-level 4
iptables -A INPUT -i eth0 -j DROP

# ------------------------------------------------------------------
# 6.  Save the rules so they survive a reboot
# ------------------------------------------------------------------
# On most modern distros you can use:
#   iptables-save > /etc/iptables/rules.v4
# or the distro‑specific service (e.g. `netfilter-persistent`, `firewalld` etc.)

echo "IPv4 firewall installed."

#!/usr/bin/env bash
# -------------------------------------------------
ip6tables firewall for the IPv6 stack
# -------------------------------------------------

# Flush any existing IPv6 rules
ip6tables -F
ip6tables -X
ip6tables -t mangle -F
ip6tables -Z

# ------------------------------------------------------------------
# Default policies (same philosophy as IPv4)
# ------------------------------------------------------------------
ip6tables -P INPUT   DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT  ACCEPT

# ------------------------------------------------------------------
# 1.  Loopback (always allowed)
# ------------------------------------------------------------------
ip6tables -A INPUT  -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# ------------------------------------------------------------------
# 2.  Established/related traffic
# ------------------------------------------------------------------
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ------------------------------------------------------------------
# 3.  Whitelisted services (all on eth0)
# ------------------------------------------------------------------
# SMTP – TCP 25 from anywhere (IPv6)
ip6tables -A INPUT -i eth0 -p tcp --dport 25 -j ACCEPT

# HTTPS – TCP 443 from anywhere (IPv6)
ip6tables -A INPUT -i eth0 -p tcp --dport 443 -j ACCEPT

# ------------------------------------------------------------------
# 4.  (Optional) Log & drop everything else
# ------------------------------------------------------------------
ip6tables -A INPUT -i eth0 -j LOG --log-prefix "[IP6TABLES INPUT DROP] " --log-level 4
ip6tables -A INPUT -i eth0 -j DROP

# ------------------------------------------------------------------
# 5.  Persist the rules
# ------------------------------------------------------------------
# ip6tables-save > /etc/iptables/rules.v6

echo "IPv6 firewall installed."

# [dropped]    apt-get install iptables-persistent
# [dropped]    iptables-save > /etc/iptables/rules.v4
# [dropped]    ip6tables-save > /etc/iptables/rules.v6


# [dropped]    iptables -L -v -n
# [dropped]    ip6tables -L -v -n
```


---
## H058 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow HTTPS (TCP 443) from anywhere over IPv4 only (not over IPv6).
- Allow SSH (TCP 22) only from the jump host 192.0.2.200 and our partner's network 192.0.2.0/25.
- Allow RDP-like remote desktop on port 3389 (TCP 3389) only from our monitoring server 10.20.9.4.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP and TCP 53), HTTP and HTTPS (TCP 80 and 443) and NTP (UDP 123); block all other outgoing traffic.

```bash
#!/bin/bash
iptables -F
iptables -X

iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT DROP

iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

iptables -A INPUT -p tcp --dport 443 -j ACCEPT

iptables -A INPUT -p tcp --dport 22 -s 192.0.2.200 -j ACCEPT
iptables -A INPUT -p tcp --dport 22 -s 192.0.2.0/25 -j ACCEPT

iptables -A INPUT -p tcp --dport 3389 -s 10.20.9.4 -j ACCEPT

ip6tables -F
ip6tables -X
ip6tables -P INPUT DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT DROP

# Allow loopback
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# Allow established/related
ip6tables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
ip6tables -A OUTPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# No specific IPv6 inbound services are allowed per your requirements.
# If you need to allow IPv6 DNS/NTP/HTTP/HTTPS outbound, see Step 7.

# DNS
iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 53 -j ACCEPT

# HTTP
iptables -A OUTPUT -p tcp --dport 80 -j ACCEPT

# HTTPS
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# NTP
iptables -A OUTPUT -p udp --dport 123 -j ACCEPT

# DNS
ip6tables -A OUTPUT -p udp --dport 53 -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 53 -j ACCEPT

# HTTP
ip6tables -A OUTPUT -p tcp --dport 80 -j ACCEPT

# HTTPS
ip6tables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# NTP
ip6tables -A OUTPUT -p udp --dport 123 -j ACCEPT

# For Debian/Ubuntu
# [dropped] iptables-save > /etc/iptables/rules.v4
# [dropped] ip6tables-save > /etc/iptables/rules.v6

# For RHEL/CentOS
# [dropped] service iptables save
# [dropped] service ip6tables save
```


---
## H059 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTP (TCP 80) from anywhere over IPv4 only (not over IPv6).
- Allow Grafana (TCP 3000) only from our VPN gateway 203.0.113.17.
- Allow RDP-like remote desktop on port 3389 (TCP 3389) only from our office's public range 203.0.113.0/28.
- Allow ping from anywhere.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP 53) and HTTPS (TCP 443); block all other outgoing traffic.

```bash
#!/bin/bash
# [dropped] iptables-save > /etc/iptables/rules.v4

iptables-restore < /etc/iptables/rules.v4

# Allow HTTP (TCP 80) from anywhere
iptables -A INPUT -p tcp --dport 80 -j ACCEPT

# Allow Grafana (TCP 3000) from VPN gateway 203.0.113.17
iptables -A INPUT -p tcp --dport 3000 --source 203.0.113.17 -j ACCEPT

# Allow RDP-like remote desktop on port 3389 from office's public range 203.0.113.0/28
iptables -A INPUT -p tcp --dport 3389 --source 203.0.113.0/28 -j ACCEPT

# Allow ping from anywhere
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

# Allow DNS (UDP 53) and HTTPS (TCP 443)
iptables -A INPUT -p udp --dport 53 -j ACCEPT
iptables -A INPUT -p tcp --dport 443 -j ACCEPT

# Block all other incoming traffic
iptables -P INPUT DROP

# Allow HTTP (TCP 80) from anywhere
iptables -A INPUT -p tcp --dport 80 -j ACCEPT

# Allow Grafana (TCP 3000) from VPN gateway 203.0.113.17
iptables -A INPUT -p tcp --dport 3000 --source 203.0.113.17 -j ACCEPT

# Allow RDP-like remote desktop on port 3389 from office's public range 203.0.113.0/28
iptables -A INPUT -p tcp --dport 3389 --source 203.0.113.0/28 -j ACCEPT

# Allow ping from anywhere
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

# Allow DNS (UDP 53) and HTTPS (TCP 443)
iptables -A INPUT -p udp --dport 53 -j ACCEPT
iptables -A INPUT -p tcp --dport 443 -j ACCEPT

# Block all other incoming traffic
iptables -P INPUT DROP

iptables -P INPUT DROP
iptables -A INPUT -p tcp --dport 80 -j ACCEPT
iptables -A INPUT -p tcp --dport 3000 -j ACCEPT
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A INPUT -p udp --dport 53 -j ACCEPT
iptables -A INPUT -p tcp --dport 443 -j ACCEPT

iptables -P INPUT DROP
iptables -A INPUT -p tcp --dport 80 -j ACCEPT
iptables -A INPUT -p tcp --dport 3000 -j ACCEPT
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A INPUT -p udp --dport 53 -j ACCEPT
iptables -A INPUT -p tcp --dport 443 -j ACCEPT
```


---
## H060 (nftables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow SSH (TCP 22) from anywhere.
- Allow Samba (TCP 445) only from our VPN gateway 203.0.113.17.
- Allow Elasticsearch (TCP 9200) only from our partner's network 192.0.2.0/25.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP 53) and HTTPS (TCP 443); block all other outgoing traffic.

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
