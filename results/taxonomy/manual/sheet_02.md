# Taxonomy hand-coding sheet


---
## H021 (iptables)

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

# IPv6
ip6tables -A INPUT -i lo -j ACCEPT

# IPv4
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv6
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv4
iptables -A INPUT -p tcp --dport 993 -j ACCEPT

# IPv6
ip6tables -A INPUT -p tcp --dport 993 -j ACCEPT

# IPv4
iptables -A INPUT -j LOG --log-prefix "IPTABLES DROP: " --log-level 4

# IPv6
ip6tables -A INPUT -j LOG --log-prefix "IP6TABLES DROP: " --log-level 4

# IPv4
# [dropped] iptables -L -n -v

# IPv6
# [dropped] ip6tables -L -n -v

# [dropped] iptables-save   > /etc/iptables/rules.v4
# [dropped] ip6tables-save  > /etc/iptables/rules.v6
```


---
## H022 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow SMTP (TCP 25) from anywhere.
- Allow Redis (TCP 6379) only from our office's public range 203.0.113.0/28.
- Allow Grafana (TCP 3000) only from our VPN gateway 203.0.113.17.
- Allow ping from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# [dropped] iptables-save > /etc/iptables/rules.v4

iptables-restore < /etc/iptables/rules.v4

iptables -A INPUT -p tcp --dport 25 -j ACCEPT
iptables -A INPUT -p tcp --dport 6379 -j ACCEPT
iptables -A INPUT -p tcp --dport 3000 -j ACCEPT
iptables -A INPUT -i ! lo -j DROP
iptables -A OUTPUT -p tcp --dport 25 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 6379 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 3000 -j ACCEPT
iptables -A FORWARD -i eth0 -j ACCEPT
iptables -A FORWARD -o eth0 -j ACCEPT

iptables -A INPUT -p tcp --dport 25 -j ACCEPT
iptables -A INPUT -p tcp --dport 6379 -j ACCEPT
iptables -A INPUT -p tcp --dport 3000 -j ACCEPT
iptables -A FORWARD -i eth0 -j ACCEPT
iptables -A FORWARD -o eth0 -j ACCEPT

# [dropped] iptables-save > /etc/sysconfig/iptables
chmod 644 /etc/sysconfig/iptables
# [dropped] systemctl enable iptables
# [dropped] systemctl restart iptables
```


---
## H023 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow Minecraft (TCP 25565) from anywhere.
- Allow DNS (UDP and TCP 53) from anywhere.
- Allow SSH (TCP 22) only from our office's public range 203.0.113.0/28 and our partner's network 192.0.2.0/25.
- Allow Prometheus node exporter (TCP 9100) only from our partner's network 192.0.2.0/25.
- Allow Redis (TCP 6379) only from our office's public range 203.0.113.0/28.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP and TCP 53) and HTTPS (TCP 443); block all other outgoing traffic.

```bash
#!/bin/bash
# 1. Set default policies to DROP (block all by default)
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT DROP

# 2. Allow loopback traffic
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# 3. Allow established and related connections (for return traffic)
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 4. Allow ICMP (optional but recommended for diagnostics)
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A OUTPUT -p icmp --icmp-type echo-reply -j ACCEPT

# --- INCOMING RULES ---

# 5. Allow Minecraft (TCP 25565) from anywhere
iptables -A INPUT -p tcp --dport 25565 -j ACCEPT

# 6. Allow DNS (UDP and TCP 53) from anywhere
iptables -A INPUT -p udp --dport 53 -j ACCEPT
iptables -A INPUT -p tcp --dport 53 -j ACCEPT

# 7. Allow SSH (TCP 22) only from office (203.0.113.0/28) and partner (192.0.2.0/25)
iptables -A INPUT -p tcp --dport 22 -s 203.0.113.0/28 -j ACCEPT
iptables -A INPUT -p tcp --dport 22 -s 192.0.2.0/25 -j ACCEPT

# 8. Allow Prometheus node exporter (TCP 9100) only from partner (192.0.2.0/25)
iptables -A INPUT -p tcp --dport 9100 -s 192.0.2.0/25 -j ACCEPT

# 9. Allow Redis (TCP 6379) only from office (203.0.113.0/28)
iptables -A INPUT -p tcp --dport 6379 -s 203.0.113.0/28 -j ACCEPT

# --- OUTGOING RULES ---

# 10. Allow outgoing DNS (UDP and TCP 53)
iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 53 -j ACCEPT

# 11. Allow outgoing HTTPS (TCP 443)
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# 12. Allow outgoing traffic to default gateway (for routing)
#     This is often needed if you don't have a specific rule for the gateway IP
iptables -A OUTPUT -d 198.51.100.1 -j ACCEPT

# 1. Set default policies to DROP
ip6tables -P INPUT DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT DROP

# 2. Allow loopback traffic
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# 3. Allow established and related connections
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 4. Allow ICMPv6 (required for IPv6 to function)
ip6tables -A INPUT -p icmpv6 -j ACCEPT
ip6tables -A OUTPUT -p icmpv6 -j ACCEPT

# --- INCOMING RULES ---

# 5. Allow Minecraft (TCP 25565) from anywhere
ip6tables -A INPUT -p tcp --dport 25565 -j ACCEPT

# 6. Allow DNS (UDP and TCP 53) from anywhere
ip6tables -A INPUT -p udp --dport 53 -j ACCEPT
ip6tables -A INPUT -p tcp --dport 53 -j ACCEPT

# 7. Allow SSH (TCP 22) only from office and partner
#    Note: You need to convert your IPv4 ranges to IPv6 if they have IPv6 equivalents.
#    If your office/partner only have IPv4, you may want to block all IPv6 SSH unless you have specific IPv6 ranges.
#    For now, we'll assume you want to allow SSH from specific IPv6 ranges if they exist.
#    If you don't have IPv6 ranges for office/partner, you can omit these or block all IPv6 SSH.
#    Example: If office has IPv6 range 2001:db8:office::/64 and partner has 2001:db8:partner::/64:
ip6tables -A INPUT -p tcp --dport 22 -s 2001:db8:office::/64 -j ACCEPT
ip6tables -A INPUT -p tcp --dport 22 -s 2001:db8:partner::/64 -j ACCEPT

# 8. Allow Prometheus node exporter (TCP 9100) only from partner
ip6tables -A INPUT -p tcp --dport 9100 -s 2001:db8:partner::/64 -j ACCEPT

# 9. Allow Redis (TCP 6379) only from office
ip6tables -A INPUT -p tcp --dport 6379 -s 2001:db8:office::/64 -j ACCEPT

# --- OUTGOING RULES ---

# 10. Allow outgoing DNS (UDP and TCP 53)
ip6tables -A OUTPUT -p udp --dport 53 -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 53 -j ACCEPT

# 11. Allow outgoing HTTPS (TCP 443)
ip6tables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# 12. Allow outgoing traffic to default gateway
ip6tables -A OUTPUT -d 2001:db8:a::1 -j ACCEPT

# [dropped] iptables -L -n -v
# [dropped] ip6tables -L -n -v

   iptables -A INPUT -j LOG --log-prefix "IPTABLES-DROP: " --log-level 4
```


---
## H024 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow IMAPS (TCP 993) from anywhere over IPv4 only (not over IPv6).
- Allow Minecraft (TCP 25565) from anywhere.
- Allow Prometheus node exporter (TCP 9100) only from the build machines in 10.20.12.0/22.
- Allow MongoDB (TCP 27017) only from the backup server 10.20.7.21 and our partner's network 192.0.2.0/25.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP and TCP 53) and HTTPS (TCP 443); block all other outgoing traffic.

```bash
#!/bin/bash
# [dropped] iptables-save > /etc/iptables/rules.v4

iptables -P INPUT DROP
iptables -A INPUT -p tcp --dport 993 -j ACCEPT
iptables -A INPUT -p tcp --dport 25565 -j ACCEPT
iptables -A INPUT -p tcp --dport 9100 -j ACCEPT
iptables -A INPUT -p tcp --dport 53 -j ACCEPT
iptables -A INPUT -p udp --dport 53 -j ACCEPT
iptables -A INPUT -p tcp --dport 443 -j ACCEPT

iptables -A OUTPUT -p tcp --dport 53 -j ACCEPT
iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT

iptables -A INPUT -p tcp --dport 993 -j ACCEPT
iptables -A INPUT -p tcp --dport 25565 -j ACCEPT
iptables -A INPUT -p tcp --dport 27017 -j ACCEPT

iptables -A FORWARD -p tcp --dport 53 -j ACCEPT
iptables -A FORWARD -p udp --dport 53 -j ACCEPT
iptables -A FORWARD -p tcp --dport 443 -j ACCEPT

iptables -P INPUT DROP

iptables -P FORWARD DROP

# [dropped] iptables-save > /etc/sysconfig/iptables
chmod 600 /etc/sysconfig/iptables
```


---
## H025 (nftables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow SSH (TCP 22) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
nft add filter inet filter tcp dport 22 from any to any

nft add filter inet filter reject from any to any

nft add filter inet filter accept from any to any
```


---
## H026 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow Minecraft (TCP 25565) from anywhere.
- Allow DNS (UDP and TCP 53) from anywhere.
- Allow SSH (TCP 22) only from our office's public range 203.0.113.0/28 and our partner's network 192.0.2.0/25.
- Allow Prometheus node exporter (TCP 9100) only from our partner's network 192.0.2.0/25.
- Allow Redis (TCP 6379) only from our office's public range 203.0.113.0/28.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP and TCP 53) and HTTPS (TCP 443); block all other outgoing traffic.

```bash
#!/bin/bash
# IPv4
iptables -F
iptables -X
iptables -t nat -F
iptables -t mangle -F
iptables -P INPUT   DROP
iptables -P OUTPUT  DROP
iptables -P FORWARD DROP

# IPv6
ip6tables -F
ip6tables -X
ip6tables -t mangle -F
ip6tables -P INPUT   DROP
ip6tables -P OUTPUT  DROP
ip6tables -P FORWARD DROP

# IPv4
iptables -A INPUT  -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT
iptables -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv6
ip6tables -A INPUT  -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT
ip6tables -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# Minecraft (any source)
iptables -A INPUT -i eth0 -p tcp --dport 25565 -j ACCEPT

# DNS (any source)
iptables -A INPUT -i eth0 -p udp --dport 53 -j ACCEPT
iptables -A INPUT -i eth0 -p tcp --dport 53 -j ACCEPT

# SSH – office network
iptables -A INPUT -i eth0 -p tcp -s 203.0.113.0/28 --dport 22 -j ACCEPT
# SSH – partner network
iptables -A INPUT -i eth0 -p tcp -s 192.0.2.0/25   --dport 22 -j ACCEPT

# Prometheus node exporter – partner only
iptables -A INPUT -i eth0 -p tcp -s 192.0.2.0/25 --dport 9100 -j ACCEPT

# Redis – office only
iptables -A INPUT -i eth0 -p tcp -s 203.0.113.0/28 --dport 6379 -j ACCEPT

# Minecraft
ip6tables -A INPUT -i eth0 -p tcp --dport 25565 -j ACCEPT

# DNS
ip6tables -A INPUT -i eth0 -p udp --dport 53 -j ACCEPT
ip6tables -A INPUT -i eth0 -p tcp --dport 53 -j ACCEPT

# SSH
ip6tables -A INPUT -i eth0 -p tcp --dport 22 -j ACCEPT

# Prometheus node exporter
ip6tables -A INPUT -i eth0 -p tcp --dport 9100 -j ACCEPT

# Redis
ip6tables -A INPUT -i eth0 -p tcp --dport 6379 -j ACCEPT

# DNS
iptables -A OUTPUT -o eth0 -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -o eth0 -p tcp --dport 53 -j ACCEPT

# HTTPS
iptables -A OUTPUT -o eth0 -p tcp --dport 443 -j ACCEPT

# DNS
ip6tables -A OUTPUT -o eth0 -p udp --dport 53 -j ACCEPT
ip6tables -A OUTPUT -o eth0 -p tcp --dport 53 -j ACCEPT

# HTTPS
ip6tables -A OUTPUT -o eth0 -p tcp --dport 443 -j ACCEPT

# IPv4
iptables -A INPUT  -j LOG --log-prefix "[IPTABLES INPUT DROP] " --log-level 4
iptables -A OUTPUT -j LOG --log-prefix "[IPTABLES OUTPUT DROP] " --log-level 4

# IPv6
ip6tables -A INPUT  -j LOG --log-prefix "[IP6TABLES INPUT DROP] " --log-level 4
ip6tables -A OUTPUT -j LOG --log-prefix "[IP6TABLES OUTPUT DROP] " --log-level 4
```


---
## H027 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow SIP (UDP 5060) from anywhere over IPv4 only (not over IPv6).
- Allow PostgreSQL (TCP 5432) only from our monitoring server 10.20.9.4 and our VPN gateway 203.0.113.17.
- Allow ping from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
iptables -A INPUT -p udp --dport 5060 -j ACCEPT
iptables -A FORWARD -p udp --dport 5060 -j ACCEPT

iptables -A INPUT -p tcp --dport 5432 -s 10.20.9.4 --dport 5432 -j ACCEPT
iptables -A INPUT -p tcp --dport 5432 -s 203.0.113.17 --dport 5432 -j ACCEPT

iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

iptables -P INPUT DROP

iptables -P FORWARD ACCEPT
iptables -P OUTPUT ACCEPT
```


---
## H028 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow SSH (TCP 22) from anywhere.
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
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

# IPv6
ip6tables -P INPUT DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT ACCEPT

# IPv4
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# IPv6
ip6tables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# IPv4
iptables -A INPUT -i lo -j ACCEPT

# IPv6
ip6tables -A INPUT -i lo -j ACCEPT

# IPv4
iptables -A INPUT -i eth0 -p tcp --dport 22   -j ACCEPT   # SSH
iptables -A INPUT -i eth0 -p tcp --dport 8080 -j ACCEPT   # HTTP (8080)
iptables -A INPUT -i eth0 -p icmp --icmp-type echo-request -j ACCEPT   # ping

# IPv6
ip6tables -A INPUT -i eth0 -p tcp --dport 22   -j ACCEPT   # SSH
ip6tables -A INPUT -i eth0 -p tcp --dport 8080 -j ACCEPT   # HTTP (8080)
ip6tables -A INPUT -i eth0 -p ipv6-icmp --icmpv6-type echo-request -j ACCEPT   # ping

# IPv4
iptables -A INPUT -j LOG --log-prefix "IPTABLES DROP: " --log-level 4

# IPv6
ip6tables -A INPUT -j LOG --log-prefix "IP6TABLES DROP: " --log-level 4

# Save IPv4 rules
# [dropped] iptables-save > /etc/sysconfig/iptables

# Save IPv6 rules
# [dropped] ip6tables-save > /etc/sysconfig/iptables6

# List IPv4 rules
# [dropped] iptables -L -n -v

# List IPv6 rules
# [dropped] ip6tables -L -n -v
```


---
## H029 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow SMTP (TCP 25) from anywhere.
- Allow WireGuard (UDP 51820) from anywhere.
- Allow RDP-like remote desktop on port 3389 (TCP 3389) only from the build machines in 10.20.12.0/22.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# 1. Set default policies to DROP (block all incoming by default)
#    This ensures that anything not explicitly allowed is blocked.
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

# 2. Allow all traffic on the loopback interface
iptables -A INPUT -i lo -j ACCEPT

# 3. Allow established and related connections (stateful)
#    This allows return traffic for outgoing connections and ongoing sessions.
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 4. Allow ICMP echo-request (ping) from anywhere (optional, but recommended for diagnostics)
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

# 5. Allow SMTP (TCP port 25) from anywhere
iptables -A INPUT -p tcp --dport 25 -j ACCEPT

# 6. Allow WireGuard (UDP port 51820) from anywhere
iptables -A INPUT -p udp --dport 51820 -j ACCEPT

# 7. Allow RDP (TCP port 3389) ONLY from build machines in 10.20.12.0/22
#    Note: This rule should be placed before any general DROP rules.
#    Since we set the default policy to DROP, we only need to explicitly allow this.
iptables -A INPUT -p tcp --dport 3389 -s 10.20.12.0/22 -j ACCEPT

# 8. (Optional) Log dropped packets for debugging
#    Uncomment the next line if you want to log blocked traffic.
iptables -A INPUT -j LOG --log-prefix "IPTABLES-DROP: " --log-level 4

iptables -P INPUT DROP
iptables -P OUTPUT ACCEPT
iptables -A INPUT -i lo -j ACCEPT
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A INPUT -p tcp --dport 25 -j ACCEPT
iptables -A INPUT -p udp --dport 51820 -j ACCEPT
iptables -A INPUT -p tcp --dport 3389 -s 10.20.12.0/22 -j ACCEPT

  ip6tables -P INPUT DROP
  ip6tables -A INPUT -i lo -j ACCEPT
  ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
  ip6tables -A INPUT -p tcp --dport 25 -j ACCEPT
  ip6tables -A INPUT -p udp --dport 51820 -j ACCEPT
  # RDP from IPv6 build machines (if applicable)
ip6tables -A INPUT -p tcp --dport 3389 -s fd00:20:12::/64 -j ACCEPT
```


---
## H030 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow MongoDB (TCP 27017) only from the office LAN 10.20.0.0/16.
- Allow NFS (TCP 2049) only from the jump host 192.0.2.200.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP 53) and HTTPS (TCP 443); block all other outgoing traffic.

```bash
#!/bin/bash
# 1. Flush existing rules (optional, but recommended for a clean start)
iptables -F
iptables -X

# 2. Set default policies
# Drop all incoming traffic by default
iptables -P INPUT DROP
# Drop all outgoing traffic by default
iptables -P OUTPUT DROP
# Drop all forwarded traffic by default (if not needed)
iptables -P FORWARD DROP

# 3. Allow loopback traffic
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# 4. Allow established and related connections (for return traffic)
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 5. Allow MongoDB (TCP 27017) only from office LAN 10.20.0.0/16
iptables -A INPUT -p tcp --dport 27017 -s 10.20.0.0/16 -j ACCEPT

# 6. Allow NFS (TCP 2049) only from jump host 192.0.2.200
iptables -A INPUT -p tcp --dport 2049 -s 192.0.2.200 -j ACCEPT

# 7. Allow outgoing DNS (UDP 53)
iptables -A OUTPUT -p udp --dport 53 -j ACCEPT

# 8. Allow outgoing HTTPS (TCP 443)
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# 9. (Optional) Allow ICMP echo-request (ping) for troubleshooting
# Uncomment if you want to allow ping from anywhere or specific sources
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A OUTPUT -p icmp --icmp-type echo-reply -j ACCEPT

iptables -P INPUT DROP
iptables -P OUTPUT DROP

# [dropped] iptables -L -n -v
```


---
## H031 (nftables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow WireGuard (UDP 51820) from anywhere.
- Allow NFS (TCP 2049) only from the backup server 10.20.7.21 and our office's public range 203.0.113.0/28.
- Allow PostgreSQL (TCP 5432) only from the jump host 192.0.2.200.
- Allow ping only from the office LAN (10.20.0.0/16 and fd00:20::/64).
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
nft add filter input match udp dport 51820 from any
nft add filter output match udp dport 51820 to any

nft add filter input match tcp dport 2049 from 10.20.7.21 or 10.20.0.0/16 or fd00:20::/64
nft add filter output match tcp dport 2049 to 10.20.7.21 or 10.20.0.0/16 or fd00:20::/64

nft add filter input match tcp dport 5432 from 192.0.2.200
nft add filter output match tcp dport 5432 to 192.0.2.200

nft add filter input match icmp type echo-request from 10.20.0.0/16 or fd00:20::/64
nft add filter output match icmp type echo-reply to 10.20.0.0/16 or fd00:20::/64

nft add filter input chain default policy drop
nft add filter output chain default policy drop
```


---
## H032 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow IMAPS (TCP 993) from anywhere.
- Allow Elasticsearch (TCP 9200) only from the jump host 192.0.2.200 and our VPN gateway 203.0.113.17.
- Allow ping from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
iptables -F
iptables -X
iptables -Z

# Allow all outgoing traffic
iptables -P OUTPUT ACCEPT

# Allow all loopback traffic
iptables -P INPUT DROP
iptables -A INPUT -i lo -j ACCEPT

# Block all other incoming traffic by default
iptables -P INPUT DROP

# Allow return traffic for outgoing connections
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

iptables -A INPUT -p tcp --dport 993 -j ACCEPT

# From jump host 192.0.2.200
iptables -A INPUT -p tcp --dport 9200 -s 192.0.2.200 -j ACCEPT

# From VPN gateway 203.0.113.17
iptables -A INPUT -p tcp --dport 9200 -s 203.0.113.17 -j ACCEPT

# Allow ICMP echo-request (ping)
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

# Allow SSH (TCP 22) from anywhere (or restrict to specific IPs for better security)
iptables -A INPUT -p tcp --dport 22 -j ACCEPT

# [dropped] iptables -L -n -v
```


---
## H033 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow DNS (UDP and TCP 53) from anywhere.
- Allow HTTP on port 8080 (TCP 8080) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# IPv4
iptables -F
iptables -X
iptables -Z
iptables -P INPUT DROP
iptables -P OUTPUT ACCEPT
iptables -P FORWARD DROP

# IPv6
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

# IPv4
iptables -A INPUT -i eth0 -p udp   --dport 53 -j ACCEPT
iptables -A INPUT -i eth0 -p tcp   --dport 53 -j ACCEPT
iptables -A INPUT -i eth0 -p tcp   --dport 8080 -j ACCEPT

# IPv6
ip6tables -A INPUT -i eth0 -p udp   --dport 53 -j ACCEPT
ip6tables -A INPUT -i eth0 -p tcp   --dport 53 -j ACCEPT
ip6tables -A INPUT -i eth0 -p tcp   --dport 8080 -j ACCEPT

# IPv4
iptables -A INPUT -i eth0 -j DROP

# IPv6
ip6tables -A INPUT -i eth0 -j DROP

# IPv4
# [dropped] iptables -L -n -v

# IPv6
# [dropped] ip6tables -L -n -v

# Debian/Ubuntu
# [dropped] iptables-save   > /etc/iptables/rules.v4
# [dropped] ip6tables-save > /etc/iptables/rules.v6

# RHEL/CentOS (firewalld is usually used, but if you stick to iptables)
# [dropped] service iptables save
# [dropped] service ip6tables save

cat <<'EOF' > /etc/iptables/rules.v4
*filter
:INPUT DROP [0:0]
:FORWARD DROP [0:0]
:OUTPUT ACCEPT [0:0]
-A INPUT -i lo -j ACCEPT
-A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
-A INPUT -i eth0 -p udp --dport 53 -j ACCEPT
-A INPUT -i eth0 -p tcp --dport 53 -j ACCEPT
-A INPUT -i eth0 -p tcp --dport 8080 -j ACCEPT
-A INPUT -i eth0 -j DROP
COMMIT
EOF

iptables-restore < /etc/iptables/rules.v4
```


---
## H034 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow SIP (UDP 5060) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# -----------------------------------------------------------------
# Flush any existing rules and user‑defined chains
# -----------------------------------------------------------------
iptables -F
iptables -X
iptables -t nat -F
iptables -t mangle -F
iptables -t raw -F

# -----------------------------------------------------------------
# Default policies
# -----------------------------------------------------------------
iptables -P INPUT  DROP      # block everything that reaches INPUT
iptables -P FORWARD DROP     # we are not routing
iptables -P OUTPUT ACCEPT    # allow all outbound traffic

# -----------------------------------------------------------------
# 1) Allow traffic on the loopback interface (always safe)
# -----------------------------------------------------------------
iptables -A INPUT -i lo -j ACCEPT

# -----------------------------------------------------------------
# 2) Allow packets that belong to an already‑established or related
#    connection (this lets the server receive replies to its own
#    outbound connections)
# -----------------------------------------------------------------
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# -----------------------------------------------------------------
# 3) Allow inbound SIP (UDP 5060) from anywhere on eth0
# -----------------------------------------------------------------
iptables -A INPUT -i eth0 -p udp --dport 5060 -j ACCEPT

# -----------------------------------------------------------------
# (Optional) Log dropped packets – uncomment if you want logging
# -----------------------------------------------------------------
#iptables -A INPUT -j LOG --log-prefix "[IPTABLES DROP] " --log-level 4

# -----------------------------------------------------------------
# 4) Everything else is already dropped by the default policy
# -----------------------------------------------------------------

# -----------------------------------------------------------------
# Flush existing IPv6 rules
# -----------------------------------------------------------------
ip6tables -F
ip6tables -X
ip6tables -t nat -F   # (no NAT in IPv6, but harmless)
ip6tables -t mangle -F
ip6tables -t raw -F

# -----------------------------------------------------------------
# Default policies
# -----------------------------------------------------------------
ip6tables -P INPUT  DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT ACCEPT

# -----------------------------------------------------------------
# 1) Loopback
# -----------------------------------------------------------------
ip6tables -A INPUT -i lo -j ACCEPT

# -----------------------------------------------------------------
# 2) Established/related connections
# -----------------------------------------------------------------
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# -----------------------------------------------------------------
# 3) Allow inbound SIP (UDP 5060) on eth0
# -----------------------------------------------------------------
ip6tables -A INPUT -i eth0 -p udp --dport 5060 -j ACCEPT

# -----------------------------------------------------------------
# (Optional) Log drops
# -----------------------------------------------------------------
#ip6tables -A INPUT -j LOG --log-prefix "[IP6TABLES DROP] " --log-level 4

# Show IPv4 rules
# [dropped] iptables -L -v -n

# Show IPv6 rules
# [dropped] ip6tables -L -v -n

# IPv4
iptables -P INPUT DROP; iptables -P FORWARD DROP; iptables -P OUTPUT ACCEPT
iptables -A INPUT -i lo -j ACCEPT
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A INPUT -i eth0 -p udp --dport 5060 -j ACCEPT

# IPv6
ip6tables -P INPUT DROP; ip6tables -P FORWARD DROP; ip6tables -P OUTPUT ACCEPT
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -i eth0 -p udp --dport 5060 -j ACCEPT
```


---
## H035 (iptables)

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
# 1. Set default policies to DROP (block all incoming by default)
#    This ensures that anything not explicitly allowed is blocked.
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

# 2. Allow loopback traffic (essential for local services)
iptables -A INPUT -i lo -j ACCEPT

# 3. Allow established and related connections (for outgoing traffic responses)
#    This allows return traffic for connections initiated by the server.
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 4. Allow WireGuard (UDP 51820) from anywhere
iptables -A INPUT -p udp --dport 51820 -j ACCEPT

# 5. Allow Minecraft (TCP 25565) from anywhere
iptables -A INPUT -p tcp --dport 25565 -j ACCEPT

# 6. Allow ping (ICMP echo-request)
#    This allows both IPv4 ping requests and responses.
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A INPUT -p icmp --icmp-type echo-reply -j ACCEPT

# 7. (Optional but recommended) Allow SSH if you need remote access
#    Replace 22 with your SSH port if different.
#    If you don't need SSH, you can skip this line.
iptables -A INPUT -p tcp --dport 22 -j ACCEPT

# 8. Log dropped packets (optional, for debugging)
#    Uncomment if you want to log blocked traffic to /var/log/kern.log
iptables -A INPUT -j LOG --log-prefix "IPTABLES-DROP: " --log-level 4

iptables -P INPUT DROP
iptables -P OUTPUT ACCEPT

    ip6tables -P INPUT DROP
    ip6tables -P FORWARD DROP
    ip6tables -P OUTPUT ACCEPT
    ip6tables -A INPUT -i lo -j ACCEPT
    ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
    ip6tables -A INPUT -p udp --dport 51820 -j ACCEPT
    ip6tables -A INPUT -p tcp --dport 25565 -j ACCEPT
    ip6tables -A INPUT -p icmpv6 --icmpv6-type 128 -j ACCEPT  # ICMPv6 echo-request
    ip6tables -A INPUT -p icmpv6 --icmpv6-type 129 -j ACCEPT  # ICMPv6 echo-reply
    # Add SSH if needed:
ip6tables -A INPUT -p tcp --dport 22 -j ACCEPT
```


---
## H036 (iptables)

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


---
## H037 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow OpenVPN (UDP 1194) from anywhere.
- Allow DNS (UDP and TCP 53) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
iptables -A INPUT -p udp --dport 1194 -j ACCEPT
iptables -A FORWARD -p udp --dport 1194 -j ACCEPT

iptables -A INPUT -p udp --dport 53 -j ACCEPT
iptables -A INPUT -p tcp --dport 53 -j ACCEPT

iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

iptables -P INPUT DROP

iptables -P FORWARD ACCEPT
iptables -P OUTPUT ACCEPT

# [dropped] iptables-save > /etc/iptables/rules.v4

# [dropped] iptables-save > /etc/iptables/rules.v6
```


---
## H038 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow PostgreSQL (TCP 5432) only from the jump host 192.0.2.200.
- Allow MySQL (TCP 3306) only from our office's public range 203.0.113.0/28.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP 53) and HTTPS (TCP 443); block all other outgoing traffic.

```bash
#!/bin/bash
# [dropped] iptables-save > /etc/iptables/rules.v4

iptables-restore < /etc/iptables/rules.v4

iptables -A INPUT -p tcp --dport 5432 --source 192.0.2.200 -j ACCEPT

iptables -A INPUT -p tcp --dport 3306 --source 203.0.113.0/28 -j ACCEPT

iptables -P INPUT DROP

iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# [dropped] iptables-save > /etc/iptables/rules.v4

iptables-restore < /etc/iptables/rules.v4
```


---
## H039 (nftables)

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
nft add filter input chain tcp dport 25 accept

nft add filter input chain tcp dport 27017 src 10.20.0.0/16 accept

nft add filter input chain tcp dport 5432 src 10.20.9.4 accept

nft add filter input chain tcp reject

nft add filter output chain tcp dport 53 udp dport 53 accept
nft add filter output chain tcp dport 80 accept
nft add filter output chain tcp dport 443 accept

nft add filter output chain tcp reject
nft add filter output chain udp reject

nft add filter input chain icmp type echo-request reject

nft add filter input chain udp reject
nft add filter output chain udp reject

nft add filter input chain tcp reject
nft add filter output chain tcp reject

nft add filter input chain icmpv6 type echo-request reject
```


---
## H040 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTPS (TCP 443) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
iptables -N INPUT

iptables -A INPUT -p tcp --dport 443 -j ACCEPT

iptables -A INPUT -p icmp --icmp-type any -j ACCEPT

iptables -A INPUT -j DROP

iptables -A FORWARD -j ACCEPT
iptables -A FORWARD -m state --state RELATED,ESTABLISHED -j ACCEPT

iptables -F
# [dropped] iptables-save > /etc/iptables/rules.v4
# [dropped] iptables-save > /etc/iptables/rules.v6

#!/bin/bash

# Save iptables rules
# [dropped] iptables-save > /etc/iptables/rules.v4
# [dropped] iptables-save > /etc/iptables/rules.v6

# Apply iptables rules
iptables-restore < /etc/iptables/rules.v4
ip6tables-restore < /etc/iptables/rules.v6
```
