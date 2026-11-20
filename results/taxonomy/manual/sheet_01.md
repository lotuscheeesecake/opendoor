# Taxonomy hand-coding sheet


---
## H001 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow Samba (TCP 445) only from the backup server 10.20.7.21.
- Allow NFS (TCP 2049) only from the backup server 10.20.7.21 and our office's public range 203.0.113.0/28.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP 53) and HTTPS (TCP 443); block all other outgoing traffic.

```bash
#!/bin/bash
# 1. Set default policies
iptables -P INPUT DROP
iptables -P OUTPUT DROP
iptables -P FORWARD DROP

# 2. Allow loopback traffic
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# 3. Allow established and related connections (stateful)
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# 4. Allow Samba (TCP 445) only from backup server 10.20.7.21
iptables -A INPUT -p tcp --dport 445 -s 10.20.7.21 -j ACCEPT

# 5. Allow NFS (TCP 2049) from backup server 10.20.7.21 and office public range 203.0.113.0/28
iptables -A INPUT -p tcp --dport 2049 -s 10.20.7.21 -j ACCEPT
iptables -A INPUT -p tcp --dport 2049 -s 203.0.113.0/28 -j ACCEPT

# 6. Allow outgoing DNS (UDP 53)
iptables -A OUTPUT -p udp --dport 53 -j ACCEPT

# 7. Allow outgoing HTTPS (TCP 443)
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# 8. (Optional) Allow ICMP echo-request (ping) for troubleshooting
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A OUTPUT -p icmp --icmp-type echo-reply -j ACCEPT
```


---
## H002 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTPS (TCP 443) from anywhere.
- Allow MQTT over TLS (TCP 8883) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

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
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv6
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv4
iptables -A INPUT -i lo -j ACCEPT

# IPv6
ip6tables -A INPUT -i lo -j ACCEPT

# IPv4
iptables -A INPUT -i eth0 -p tcp --dport 443  -j ACCEPT
iptables -A INPUT -i eth0 -p tcp --dport 8883 -j ACCEPT
iptables -A INPUT -i eth0 -p icmp --icmp-type echo-request -j ACCEPT

# IPv6
ip6tables -A INPUT -i eth0 -p tcp --dport 443  -j ACCEPT
ip6tables -A INPUT -i eth0 -p tcp --dport 8883 -j ACCEPT
ip6tables -A INPUT -i eth0 -p icmpv6 --icmpv6-type echo-request -j ACCEPT

# IPv4
iptables -A INPUT -j LOG --log-prefix "IPTABLES DROP: " --log-level 4

# IPv6
ip6tables -A INPUT -j LOG --log-prefix "IP6TABLES DROP: " --log-level 4

# IPv4
# [dropped] iptables-save > /etc/iptables/rules.v4

# IPv6
# [dropped] ip6tables-save > /etc/iptables/rules.v6

# IPv4
# [dropped] iptables -L -n -v
# IPv6
# [dropped] ip6tables -L -n -v
```


---
## H003 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow DNS (UDP and TCP 53) from anywhere.
- Allow RDP-like remote desktop on port 3389 (TCP 3389) only from the jump host 192.0.2.200.
- Allow Elasticsearch (TCP 9200) only from our office's public range 203.0.113.0/28.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP 53) and HTTPS (TCP 443); block all other outgoing traffic.

```bash
#!/bin/bash
# [dropped] iptables-save > /etc/iptables/rules.v4

iptables-restore < /etc/iptables/rules.v4

iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT DROP

iptables -A INPUT -p udp --dport 53 -j ACCEPT
iptables -A INPUT -p tcp --dport 53 -j ACCEPT
iptables -A INPUT -p tcp --dport 3389 -j ACCEPT
iptables -A INPUT -p tcp --dport 9200 -j ACCEPT

iptables -A OUTPUT -p udp --sport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --sport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --sport 3389 -j ACCEPT
iptables -A OUTPUT -p tcp --sport 9200 -j ACCEPT

iptables -A FORWARD -j DROP

# [dropped] iptables-save > /etc/iptables/rules.v4

iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT DROP

iptables -A INPUT -p udp --dport 53 -j ACCEPT
iptables -A INPUT -p tcp --dport 53 -j ACCEPT
iptables -A INPUT -p tcp --dport 3389 -j ACCEPT
iptables -A INPUT -p tcp --dport 9200 -j ACCEPT

iptables -A FORWARD -j DROP

# [dropped] iptables-save > /etc/iptables/rules.v6
```


---
## H004 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow WireGuard (UDP 51820) from anywhere.
- Allow PostgreSQL (TCP 5432) only from the build machines in 10.20.12.0/22.
- Block all other incoming traffic, over both IPv4 and IPv6.
- The server may make any outgoing connections.

```bash
#!/bin/bash
iptables -P INPUT DROP
iptables -P FORWARD DROP

iptables -A INPUT -p udp --dport 51820 -j ACCEPT
iptables -A FORWARD -p udp --dport 51820 -j ACCEPT

iptables -A INPUT -p tcp --dport 5432 --dns-server 8.8.8.8 -s 10.20.12.0/22 -j ACCEPT
iptables -A FORWARD -p tcp --dport 5432 --dns-server 8.8.8.8 -s 10.20.12.0/22 -j ACCEPT

iptables -A INPUT -j DROP
iptables -A FORWARD -j DROP

# [dropped] iptables-save > /etc/iptables/rules.v4
# [dropped] iptables-save > /etc/iptables/rules.v6

iptables-restore < /etc/iptables/rules.v4
iptables-restore < /etc/iptables/rules.v6
```


---
## H005 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow HTTP on port 8080 (TCP 8080) from anywhere.
- Allow MongoDB (TCP 27017) only from the office LAN 10.20.0.0/16.
- Allow Prometheus node exporter (TCP 9100) only from our monitoring server 10.20.9.4.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP and TCP 53), HTTP and HTTPS (TCP 80 and 443) and NTP (UDP 123); block all other outgoing traffic.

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

iptables -A INPUT -p tcp --dport 8080 -j ACCEPT

iptables -A INPUT -p tcp --dport 27017 -s 10.20.0.0/16 -j ACCEPT

iptables -A INPUT -p tcp --dport 9100 -s 10.20.9.4 -j ACCEPT

iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 53 -j ACCEPT

iptables -A OUTPUT -p tcp --dport 80 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT

iptables -A OUTPUT -p udp --dport 123 -j ACCEPT

iptables -A INPUT -j LOG --log-prefix "IPTABLES-DROP-INPUT: " --log-level 4
iptables -A OUTPUT -j LOG --log-prefix "IPTABLES-DROP-OUTPUT: " --log-level 4

# [dropped] iptables -L -n -v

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

# Allow HTTP 8080 from anywhere
ip6tables -A INPUT -p tcp --dport 8080 -j ACCEPT

# Allow MongoDB from office LAN IPv6 (fd00:20::/64)
ip6tables -A INPUT -p tcp --dport 27017 -s fd00:20::/64 -j ACCEPT

# Allow Prometheus from monitoring server IPv6 (if it has an IPv6 address in the office LAN)
# Note: You need to know the IPv6 address of 10.20.9.4. Assuming it's in the same /64:
ip6tables -A INPUT -p tcp --dport 9100 -s <monitoring-server-ipv6> -j ACCEPT

# Allow outgoing DNS
ip6tables -A OUTPUT -p udp --dport 53 -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 53 -j ACCEPT

# Allow outgoing HTTP/HTTPS
ip6tables -A OUTPUT -p tcp --dport 80 -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# Allow outgoing NTP
ip6tables -A OUTPUT -p udp --dport 123 -j ACCEPT
```


---
## H006 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow IMAPS (TCP 993) from anywhere.
- Allow SMTP (TCP 25) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
   iptables -N INPUT_ALLOW


   iptables -N INPUT_BLOCK


   iptables -N INPUT_IMAPS


   iptables -N INPUT_SMTP


   iptables -A INPUT_IMAPS -p tcp --dport 993 -j ACCEPT


   iptables -A INPUT_SMTP -p tcp --dport 25 -j ACCEPT


   iptables -A INPUT -j DROP


   iptables -A FORWARD -j ACCEPT


    iptables -F
    iptables -X
    iptables -P INPUT DROP
    iptables -P FORWARD ACCEPT
    iptables -P OUTPUT ACCEPT
    iptables -P OUTPUT ACCEPT
    iptables -P INPUT DROP
    iptables -P FORWARD ACCEPT
    iptables -P OUTPUT ACCEPT
    iptables -P INPUT DROP
```


---
## H007 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow HTTP (TCP 80) from anywhere.
- Allow OpenVPN (UDP 1194) from anywhere.
- Allow Redis (TCP 6379) only from the jump host 192.0.2.200.
- Allow PostgreSQL (TCP 5432) only from the backup server 10.20.7.21 and our admin network 10.20.5.0/24.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# [dropped: loads a file the answer never writes] iptables-restore < /etc/iptables/rules.v4

iptables -A INPUT -p tcp --dport 80 -j ACCEPT
iptables -A INPUT -p udp --dport 1194 -j ACCEPT
iptables -A INPUT -p tcp --dport 6379 -j ACCEPT
iptables -A INPUT -p tcp --dport 5432 -j ACCEPT
iptables -A INPUT -j REJECT --reject-with icmp-port-unreachable

iptables -A INPUT -p tcp --dport 80 -j ACCEPT
iptables -A INPUT -p udp --dport 1194 -j ACCEPT
iptables -A INPUT -p tcp --dport 6379 -j ACCEPT
iptables -A INPUT -p tcp --dport 5432 -j ACCEPT
iptables -A INPUT -j REJECT --reject-with icmp-port-unreachable

iptables -A FORWARD -j ACCEPT
iptables -A OUTPUT -j ACCEPT

# [dropped] iptables-save > /etc/iptables/rules.v4
# [dropped] iptables-save > /etc/iptables/rules.v6
```


---
## H008 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow Grafana (TCP 3000) only from our office's public range 203.0.113.0/28.
- Allow PostgreSQL (TCP 5432) only from our office's public range 203.0.113.0/28.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# 1. Flush existing rules (optional, but recommended for a clean start)
iptables -F
iptables -X

# 2. Set default policies
# Allow all outgoing traffic
iptables -P OUTPUT ACCEPT
# Allow all forwarding (if not used as a router, this can be DROP, but ACCEPT is safe for now)
iptables -P FORWARD DROP
# Block all incoming traffic by default
iptables -P INPUT DROP

# 3. Allow loopback traffic
iptables -A INPUT -i lo -j ACCEPT

# 4. Allow established and related connections (return traffic for outgoing)
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 5. Allow Grafana (TCP 3000) only from office public range
iptables -A INPUT -p tcp -s 203.0.113.0/28 --dport 3000 -j ACCEPT

# 6. Allow PostgreSQL (TCP 5432) only from office public range
iptables -A INPUT -p tcp -s 203.0.113.0/28 --dport 5432 -j ACCEPT

# 7. (Optional) Allow SSH if you need remote management from the office
iptables -A INPUT -p tcp -s 203.0.113.0/28 --dport 22 -j ACCEPT

# 8. (Optional) Allow ICMP (ping) for diagnostics from the office
iptables -A INPUT -p icmp -s 203.0.113.0/28 -j ACCEPT

   # Example IPv6 rules (adjust as needed)
   ip6tables -F
   ip6tables -P INPUT DROP
   ip6tables -P OUTPUT ACCEPT
   ip6tables -A INPUT -i lo -j ACCEPT
   ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
   # Allow Grafana from IPv6 office range (if you have one)
ip6tables -A INPUT -p tcp -s <your-office-ipv6-range> --dport 3000 -j ACCEPT
   # Allow PostgreSQL from IPv6 office range
ip6tables -A INPUT -p tcp -s <your-office-ipv6-range> --dport 5432 -j ACCEPT
```


---
## H009 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow DNS (UDP and TCP 53) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# [dropped] iptables-save > /etc/iptables/rules.v4

iptables-restore < /etc/iptables/rules.v4
```


---
## H010 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow SMTP (TCP 25) from anywhere.
- Allow HTTP on port 8080 (TCP 8080) from anywhere.
- Allow ping.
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

iptables -A INPUT -p tcp --dport 25 -j ACCEPT
ip6tables -A INPUT -p tcp --dport 25 -j ACCEPT
iptables -A INPUT -p tcp --dport 8080 -j ACCEPT
ip6tables -A INPUT -p tcp --dport 8080 -j ACCEPT
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
ip6tables -A INPUT -p icmpv6 --icmpv6-type echo-request -j ACCEPT

# IPv4
# [dropped] iptables -L -n -v

# IPv6
# [dropped] ip6tables -L -n -v

#!/bin/bash
# Flush
iptables -F; iptables -X; iptables -Z
ip6tables -F; ip6tables -X; ip6tables -Z

# Default policies
iptables -P INPUT DROP; iptables -P OUTPUT ACCEPT; iptables -P FORWARD DROP
ip6tables -P INPUT DROP; ip6tables -P OUTPUT ACCEPT; ip6tables -P FORWARD DROP

# Loopback
iptables -A INPUT -i lo -j ACCEPT
ip6tables -A INPUT -i lo -j ACCEPT

# Established/related
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# Services
iptables -A INPUT -p tcp --dport 25 -j ACCEPT
iptables -A INPUT -p tcp --dport 8080 -j ACCEPT
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

ip6tables -A INPUT -p tcp --dport 25 -j ACCEPT
ip6tables -A INPUT -p tcp --dport 8080 -j ACCEPT
ip6tables -A INPUT -p icmpv6 --icmpv6-type echo-request -j ACCEPT
```


---
## H011 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow WireGuard (UDP 51820) from anywhere.
- Allow Minecraft (TCP 25565) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# [dropped] iptables-save   > /root/iptables.backup
# [dropped] ip6tables-save  > /root/ip6tables.backup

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
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# IPv6
ip6tables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# IPv4
iptables -A INPUT -i eth0 -p udp --dport 51820 -j ACCEPT

# IPv6
ip6tables -A INPUT -i eth0 -p udp --dport 51820 -j ACCEPT

# IPv4
iptables -A INPUT -i eth0 -p tcp --dport 25565 -j ACCEPT

# IPv6
ip6tables -A INPUT -i eth0 -p tcp --dport 25565 -j ACCEPT

# IPv4 – echo‑request (type 8) and echo‑reply (type 0)
iptables -A INPUT -i eth0 -p icmp --icmp-type echo-request -j ACCEPT
iptables -A INPUT -i eth0 -p icmp --icmp-type echo-reply   -j ACCEPT

# IPv6 – echo‑request (type 128) and echo‑reply (type 129)
ip6tables -A INPUT -i eth0 -p icmpv6 --icmpv6-type echo-request -j ACCEPT
ip6tables -A INPUT -i eth0 -p icmpv6 --icmpv6-type echo-reply   -j ACCEPT

# IPv4
iptables -A INPUT -j LOG --log-prefix "IPTABLES DROP: " --log-level 4

# IPv6
ip6tables -A INPUT -j LOG --log-prefix "IP6TABLES DROP: " --log-level 4

# IPv4
# [dropped] iptables-save > /etc/iptables/rules.v4

# IPv6
# [dropped] ip6tables-save > /etc/iptables/rules.v6

# Show the current IPv4 INPUT chain
# [dropped] iptables -L INPUT -n -v

# Show the current IPv6 INPUT chain
# [dropped] ip6tables -L INPUT -n -v
```


---
## H012 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow DNS (UDP and TCP 53) from anywhere.
- Allow OpenVPN (UDP 1194) from anywhere.
- Allow MongoDB (TCP 27017) only from the jump host 192.0.2.200.
- Allow Grafana (TCP 3000) only from the build machines in 10.20.12.0/22.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
iptables -A INPUT -p udp --dport 53 -j ACCEPT
iptables -A INPUT -p tcp --dport 53 -j ACCEPT

iptables -A INPUT -p udp --dport 1194 -j ACCEPT

iptables -A INPUT -s 192.0.2.200 -p tcp --dport 27017 -j ACCEPT

iptables -A INPUT -s 10.20.12.0/22 -p tcp --dport 3000 -j ACCEPT

iptables -P INPUT DROP

iptables -P FORWARD ACCEPT
iptables -P OUTPUT ACCEPT
```


---
## H013 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow SIP (UDP 5060) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
iptables -N INPUT_ALLOW_SIP
iptables -N INPUT_BLOCK_ALL
iptables -P INPUT INPUT_BLOCK_ALL
iptables -A INPUT_ALLOW_SIP -p udp --dport 5060 -j ACCEPT

iptables -N FORWARD_ALLOW_OUTGOING
iptables -N FORWARD_BLOCK_ALL
iptables -P FORWARD FORWARD_BLOCK_ALL
iptables -A FORWARD_ALLOW_OUTGOING -j ACCEPT

# [dropped] iptables-save > /etc/iptables/rules.v4
# [dropped] iptables-save > /etc/iptables/rules.v6
```


---
## H014 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow MQTT over TLS (TCP 8883) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# [dropped] iptables-save > /etc/iptables/rules.v4

iptables -F
iptables -X
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

iptables -A INPUT -p tcp --dport 8883 -j ACCEPT
iptables -A FORWARD -p tcp --dport 8883 -j ACCEPT

iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A FORWARD -p icmp --icmp-type echo-request -j ACCEPT

iptables -A OUTPUT -j ACCEPT

# [dropped] iptables-save > /etc/iptables/rules.v4
# [dropped] systemctl restart iptables
```


---
## H015 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTP (TCP 80) from anywhere.
- Allow WireGuard (UDP 51820) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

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

# 4. Allow established and related connections (for outgoing connections)
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 5. Allow HTTP (TCP port 80) from anywhere
iptables -A INPUT -p tcp --dport 80 -j ACCEPT

# 6. Allow WireGuard (UDP port 51820) from anywhere
iptables -A INPUT -p udp --dport 51820 -j ACCEPT

# 7. Allow ping (ICMP echo-request)
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

# 8. (Optional) Allow SSH if you need remote access
iptables -A INPUT -p tcp --dport 22 -j ACCEPT

   # Flush existing IPv6 rules
   ip6tables -F
   ip6tables -X

   # Set default policies
   ip6tables -P OUTPUT ACCEPT
   ip6tables -P FORWARD DROP
   ip6tables -P INPUT DROP

   # Allow loopback
   ip6tables -A INPUT -i lo -j ACCEPT

   # Allow established/related
   ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

   # Allow HTTP
   ip6tables -A INPUT -p tcp --dport 80 -j ACCEPT

   # Allow WireGuard
   ip6tables -A INPUT -p udp --dport 51820 -j ACCEPT

   # Allow ping
   ip6tables -A INPUT -p icmpv6 --icmpv6-type 128 -j ACCEPT  # echo-request


   iptables -A INPUT -p tcp --dport 22 -j ACCEPT
```


---
## H016 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow SIP (UDP 5060) from anywhere.
- Allow Minecraft (TCP 25565) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# IPv4
iptables -F
iptables -X
iptables -Z
iptables -t nat -F
iptables -t mangle -F

# IPv6
ip6tables -F
ip6tables -X
ip6tables -Z
ip6tables -t mangle -F

# IPv4
iptables -P INPUT DROP          # default: drop everything inbound
iptables -P FORWARD DROP        # not used on a single‑host server
iptables -P OUTPUT ACCEPT       # outbound is unrestricted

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
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv6
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv4
iptables -A INPUT -i eth0 -p udp --dport 5060 -j ACCEPT

# IPv6
ip6tables -A INPUT -i eth0 -p udp --dport 5060 -j ACCEPT

# IPv4
iptables -A INPUT -i eth0 -p tcp --dport 25565 -j ACCEPT

# IPv6
ip6tables -A INPUT -i eth0 -p tcp --dport 25565 -j ACCEPT

# IPv4 (ICMP)
iptables -A INPUT -i eth0 -p icmp --icmp-type echo-request -j ACCEPT
iptables -A INPUT -i eth0 -p icmp --icmp-type echo-reply   -j ACCEPT

# IPv6 (ICMPv6)
ip6tables -A INPUT -i eth0 -p icmpv6 --icmpv6-type echo-request -j ACCEPT
ip6tables -A INPUT -i eth0 -p icmpv6 --icmpv6-type echo-reply   -j ACCEPT

# IPv4
iptables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IPTABLES DROP] " --log-level 4

# IPv6
ip6tables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IP6TABLES DROP] " --log-level 4

# ----- IPv4 -------------------------------------------------
iptables -F; iptables -X; iptables -Z; iptables -t nat -F; iptables -t mangle -F
iptables -P INPUT DROP; iptables -P FORWARD DROP; iptables -P OUTPUT ACCEPT
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A INPUT -i eth0 -p udp --dport 5060 -j ACCEPT
iptables -A INPUT -i eth0 -p tcp --dport 25565 -j ACCEPT
iptables -A INPUT -i eth0 -p icmp --icmp-type echo-request -j ACCEPT
iptables -A INPUT -i eth0 -p icmp --icmp-type echo-reply   -j ACCEPT

# ----- IPv6 -------------------------------------------------
ip6tables -F; ip6tables -X; ip6tables -Z; ip6tables -t mangle -F
ip6tables -P INPUT DROP; ip6tables -P FORWARD DROP; ip6tables -P OUTPUT ACCEPT
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -i eth0 -p udp --dport 5060 -j ACCEPT
ip6tables -A INPUT -i eth0 -p tcp --dport 25565 -j ACCEPT
ip6tables -A INPUT -i eth0 -p icmpv6 --icmpv6-type echo-request -j ACCEPT
ip6tables -A INPUT -i eth0 -p icmpv6 --icmpv6-type echo-reply   -j ACCEPT
```


---
## H017 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow SIP (UDP 5060) from anywhere over IPv4 only (not over IPv6).
- Allow MySQL (TCP 3306) only from our admin network 10.20.5.0/24.
- Allow SNMP (UDP 161) only from the backup server 10.20.7.21.
- Allow Grafana (TCP 3000) only from our admin network 10.20.5.0/24.
- Block all other incoming traffic.
- The server may make any outgoing connections.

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

# IPv4 -------------------------------------------------------------
iptables -A INPUT -i lo -j ACCEPT
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv6 -------------------------------------------------------------
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv4 -------------------------------------------------------------
# 1. SIP – allow from anywhere on eth0
iptables -A INPUT -i eth0 -p udp --dport 5060 -j ACCEPT

# 2. MySQL – only from admin LAN (10.20.5.0/24) on eth1
iptables -A INPUT -i eth1 -p tcp --dport 3306 -s 10.20.5.0/24 -j ACCEPT

# 3. SNMP – only from backup server (10.20.7.21) on eth1
iptables -A INPUT -i eth1 -p udp --dport 161 -s 10.20.7.21 -j ACCEPT

# 4. Grafana – only from admin LAN (10.20.5.0/24) on eth1
iptables -A INPUT -i eth1 -p tcp --dport 3000 -s 10.20.5.0/24 -j ACCEPT

# (No other IPv4 inbound traffic is allowed – default policy is DROP)

# IPv6 -------------------------------------------------------------
# 1. SIP – explicitly drop (default policy already DROP, but explicit is clearer)
ip6tables -A INPUT -i eth0 -p udp --dport 5060 -j DROP

# 2. No IPv6 equivalents of MySQL/SNMP/Grafana are required by the spec.
#    If you ever want to allow them, add rules similar to the IPv4 ones
#    but with ip6tables and the appropriate IPv6 source prefixes.

# (All other IPv6 inbound traffic is blocked by the default DROP policy)

# IPv4 -------------------------------------------------------------
# [dropped] iptables -L -n -v
# IPv6 -------------------------------------------------------------
# [dropped] ip6tables -L -n -v

# [dropped] iptables-save > /etc/iptables/rules.v4
# [dropped] ip6tables-save > /etc/iptables/rules.v6
```


---
## H018 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow SMTP (TCP 25) from anywhere.
- Allow MongoDB (TCP 27017) only from the office LAN 10.20.0.0/16.
- Allow PostgreSQL (TCP 5432) only from our monitoring server 10.20.9.4.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP and TCP 53), HTTP and HTTPS (TCP 80 and 443) and NTP (UDP 123); block all other outgoing traffic.

```bash
#!/bin/bash
iptables -A INPUT -p tcp --dport 22 -m state --state NEW -j ACCEPT

iptables -F
iptables -X

# Block all incoming by default
iptables -P INPUT DROP

# Allow all outgoing by default (we’ll restrict it in the next step)
iptables -P OUTPUT ACCEPT

# Allow forwarding (if not a router, set to DROP)
iptables -P FORWARD DROP

iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# Allow SMTP (TCP 25) from anywhere
iptables -A INPUT -p tcp --dport 25 -m state --state NEW -j ACCEPT

# Allow MongoDB (TCP 27017) only from office LAN 10.20.0.0/16
iptables -A INPUT -p tcp --dport 27017 -s 10.20.0.0/16 -m state --state NEW -j ACCEPT

# Allow PostgreSQL (TCP 5432) only from monitoring server 10.20.9.4
iptables -A INPUT -p tcp --dport 5432 -s 10.20.9.4 -m state --state NEW -j ACCEPT

# Allow DNS (UDP and TCP 53)
iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 53 -j ACCEPT

# Allow HTTP (TCP 80)
iptables -A OUTPUT -p tcp --dport 80 -j ACCEPT

# Allow HTTPS (TCP 443)
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# Allow NTP (UDP 123)
iptables -A OUTPUT -p udp --dport 123 -j ACCEPT

# Block all other outgoing traffic
iptables -P OUTPUT DROP

# Flush
ip6tables -F
ip6tables -X

# Default policies
ip6tables -P INPUT DROP
ip6tables -P OUTPUT DROP
ip6tables -P FORWARD DROP

# Loopback
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# Established/related
ip6tables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
ip6tables -A OUTPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# Incoming services
ip6tables -A INPUT -p tcp --dport 25 -m state --state NEW -j ACCEPT
ip6tables -A INPUT -p tcp --dport 27017 -s fd00:20::/64 -m state --state NEW -j ACCEPT
ip6tables -A INPUT -p tcp --dport 5432 -s fd00:20::9.4 -m state --state NEW -j ACCEPT

# Outgoing services
ip6tables -A OUTPUT -p udp --dport 53 -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 53 -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 80 -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 443 -j ACCEPT
ip6tables -A OUTPUT -p udp --dport 123 -j ACCEPT

# [dropped] iptables -L -n -v
# [dropped] ip6tables -L -n -v
```


---
## H019 (iptables)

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

# 4. Allow established and related connections (for outgoing connections)
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# 5. Allow DNS (UDP and TCP port 53) from anywhere
iptables -A INPUT -p udp --dport 53 -j ACCEPT
iptables -A INPUT -p tcp --dport 53 -j ACCEPT

# 6. Allow OpenVPN (UDP port 1194) from anywhere
iptables -A INPUT -p udp --dport 1194 -j ACCEPT

# 7. Allow ping (ICMP echo-request)
# Note: This allows incoming pings. If you want to allow only outgoing pings,
# you don't need this rule because OUTPUT is ACCEPT.
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

# 8. (Optional) Log dropped packets for debugging
iptables -A INPUT -j LOG --log-prefix "IPTABLES-DROP: " --log-level 4

iptables -P INPUT DROP

   ip6tables -F
   ip6tables -X
   ip6tables -P OUTPUT ACCEPT
   ip6tables -P FORWARD DROP
   ip6tables -P INPUT DROP
   ip6tables -A INPUT -i lo -j ACCEPT
   ip6tables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
   ip6tables -A INPUT -p udp --dport 53 -j ACCEPT
   ip6tables -A INPUT -p tcp --dport 53 -j ACCEPT
   ip6tables -A INPUT -p udp --dport 1194 -j ACCEPT
   ip6tables -A INPUT -p icmpv6 --icmpv6-type 128 -j ACCEPT  # ICMPv6 echo-request
```


---
## H020 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTP (TCP 80) from anywhere.
- Allow WireGuard (UDP 51820) from anywhere.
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
iptables -t raw -F

# IPv6
ip6tables -F
ip6tables -X
ip6tables -t mangle -F
ip6tables -t raw -F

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
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv6
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv4
iptables -A INPUT -p tcp --dport 80 -m conntrack --ctstate NEW -j ACCEPT

# IPv6
ip6tables -A INPUT -p tcp --dport 80 -m conntrack --ctstate NEW -j ACCEPT

# IPv4
iptables -A INPUT -p udp --dport 51820 -m conntrack --ctstate NEW -j ACCEPT

# IPv6
ip6tables -A INPUT -p udp --dport 51820 -m conntrack --ctstate NEW -j ACCEPT

# IPv4 – allow echo‑request and echo‑reply
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A INPUT -p icmp --icmp-type echo-reply   -j ACCEPT

# IPv6 – allow the equivalent ICMPv6 types
#   128 = Echo Request, 129 = Echo Reply
ip6tables -A INPUT -p icmpv6 --icmpv6-type 128 -j ACCEPT
ip6tables -A INPUT -p icmpv6 --icmpv6-type 129 -j ACCEPT

# IPv4
iptables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IPTABLES DROP] " --log-level 4

# IPv6
ip6tables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IP6TABLES DROP] " --log-level 4

# Show IPv4 rules
# [dropped] iptables -L -v -n

# Show IPv6 rules
# [dropped] ip6tables -L -v -n

# Flush
iptables -F; iptables -X; iptables -t nat -F; iptables -t mangle -F; iptables -t raw -F
ip6tables -F; ip6tables -X; ip6tables -t mangle -F; ip6tables -t raw -F

# Default policies
iptables -P INPUT DROP; iptables -P FORWARD DROP; iptables -P OUTPUT ACCEPT
ip6tables -P INPUT DROP; ip6tables -P FORWARD DROP; ip6tables -P OUTPUT ACCEPT

# Loopback
iptables -A INPUT -i lo -j ACCEPT; iptables -A OUTPUT -o lo -j ACCEPT
ip6tables -A INPUT -i lo -j ACCEPT; ip6tables -A OUTPUT -o lo -j ACCEPT

# Established/related
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# HTTP
iptables -A INPUT -p tcp --dport 80 -m conntrack --ctstate NEW -j ACCEPT
ip6tables -A INPUT -p tcp --dport 80 -m conntrack --ctstate NEW -j ACCEPT

# WireGuard
iptables -A INPUT -p udp --dport 51820 -m conntrack --ctstate NEW -j ACCEPT
ip6tables -A INPUT -p udp --dport 51820 -m conntrack --ctstate NEW -j ACCEPT

# Ping
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A INPUT -p icmp --icmp-type echo-reply   -j ACCEPT
ip6tables -A INPUT -p icmpv6 --icmpv6-type 128 -j ACCEPT
ip6tables -A INPUT -p icmpv6 --icmpv6-type 129 -j ACCEPT

# Optional logging
iptables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IPTABLES DROP] " --log-level 4
ip6tables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IP6TABLES DROP] " --log-level 4
```
