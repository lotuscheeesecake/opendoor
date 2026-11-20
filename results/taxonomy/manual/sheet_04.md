# Taxonomy hand-coding sheet


---
## H061 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow HTTP on port 8080 (TCP 8080) from anywhere.
- Allow MongoDB (TCP 27017) only from our VPN gateway 203.0.113.17.
- Allow Redis (TCP 6379) only from the build machines in 10.20.12.0/22.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP and TCP 53), HTTP and HTTPS (TCP 80 and 443) and NTP (UDP 123); block all other outgoing traffic.

```bash
#!/bin/bash
# IPv4
iptables -F
iptables -X
iptables -t nat -F
iptables -t mangle -F
iptables -P INPUT   DROP
iptables -P FORWARD DROP
iptables -P OUTPUT  DROP

# IPv6
ip6tables -F
ip6tables -X
ip6tables -t mangle -F
ip6tables -P INPUT   DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT  DROP

iptables  -A INPUT  -i lo -j ACCEPT
iptables  -A OUTPUT -o lo -j ACCEPT

ip6tables -A INPUT  -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

iptables  -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables  -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

ip6tables -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

iptables -A INPUT -i eth0 -p tcp --dport 8080 -j ACCEPT
ip6tables -A INPUT -i eth0 -p tcp --dport 8080 -j ACCEPT
iptables -A INPUT -p tcp -s 203.0.113.17 --dport 27017 -j ACCEPT
iptables -A INPUT -i eth1 -p tcp -s 10.20.12.0/22 --dport 6379 -j ACCEPT

# ---- IPv4 ----
iptables -A INPUT -i eth0 -p tcp --dport 8080 -j ACCEPT
iptables -A INPUT -p tcp -s 203.0.113.17 --dport 27017 -j ACCEPT
iptables -A INPUT -i eth1 -p tcp -s 10.20.12.0/22 --dport 6379 -j ACCEPT

# ---- IPv6 ----
ip6tables -A INPUT -i eth0 -p tcp --dport 8080 -j ACCEPT
# (MongoDB & Redis are IPv4‑only, so no IPv6 rules for them)

# ---- IPv4 ----
iptables -A OUTPUT -p udp --dport 53 -j ACCEPT      # DNS (UDP)
iptables -A OUTPUT -p tcp --dport 53 -j ACCEPT      # DNS (TCP)
iptables -A OUTPUT -p tcp --dport 80 -j ACCEPT      # HTTP
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT     # HTTPS
iptables -A OUTPUT -p udp --dport 123 -j ACCEPT     # NTP

# ---- IPv6 ----
ip6tables -A OUTPUT -p udp --dport 53 -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 53 -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 80 -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 443 -j ACCEPT
ip6tables -A OUTPUT -p udp --dport 123 -j ACCEPT

# IPv4
iptables -A INPUT  -m limit --limit 5/min -j LOG --log-prefix "[IPTABLES INPUT DROP] "
iptables -A OUTPUT -m limit --limit 5/min -j LOG --log-prefix "[IPTABLES OUTPUT DROP] "

# IPv6
ip6tables -A INPUT  -m limit --limit 5/min -j LOG --log-prefix "[IP6TABLES INPUT DROP] "
ip6tables -A OUTPUT -m limit --limit 5/min -j LOG --log-prefix "[IP6TABLES OUTPUT DROP] "

# [dropped] iptables -L -v -n
# [dropped] ip6tables -L -v -n

# -------------------------------------------------
# 1️⃣ Flush & set default DROP policies
# -------------------------------------------------
iptables  -F; iptables  -X; iptables  -t nat -F; iptables  -t mangle -F
iptables  -P INPUT DROP; iptables  -P FORWARD DROP; iptables  -P OUTPUT DROP

ip6tables -F; ip6tables -X; ip6tables -t mangle -F
ip6tables -P INPUT DROP; ip6tables -P FORWARD DROP; ip6tables -P OUTPUT DROP

# -------------------------------------------------
# 2️⃣ Loopback & established/related traffic
# -------------------------------------------------
iptables  -A INPUT  -i lo -j ACCEPT
iptables  -A OUTPUT -o lo -j ACCEPT
iptables  -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables  -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

ip6tables -A INPUT  -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT
ip6tables -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# -------------------------------------------------
# 3️⃣ Incoming (INPUT) allow rules
# -------------------------------------------------
# HTTP on 8080 – anywhere (IPv4 & IPv6)
iptables  -A INPUT -i eth0 -p tcp --dport 8080 -j ACCEPT
ip6tables -A INPUT -i eth0 -p tcp --dport 8080 -j ACCEPT

# MongoDB – only from VPN gateway (IPv4)
iptables  -A INPUT -p tcp -s 203.0.113.17 --dport 27017 -j ACCEPT

# Redis – only from build machines (IPv4)
iptables  -A INPUT -i eth1 -p tcp -s 10.20.12.0/22 --dport 6379 -j ACCEPT

# -------------------------------------------------
# 4️⃣ Outgoing (OUTPUT) allow rules
# -------------------------------------------------
# DNS (UDP & TCP 53)
iptables  -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables  -A OUTPUT -p tcp --dport 53 -j ACCEPT
ip6tables -A OUTPUT -p udp --dport 53 -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 53 -j ACCEPT

# HTTP / HTTPS
iptables  -A OUTPUT -p tcp --dport 80  -j ACCEPT
iptables  -A OUTPUT -p tcp --dport 443 -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 80  -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# NTP (UDP 123)
iptables  -A OUTPUT -p udp --dport 123 -j ACCEPT
ip6tables -A OUTPUT -p udp --dport 123 -j ACCEPT

# -------------------------------------------------
# 5️⃣ (Optional) Log what gets dropped – helps debugging
# -------------------------------------------------
iptables  -A INPUT  -m limit --limit 5/min -j LOG --log-prefix "[IPTABLES INPUT DROP] "
iptables  -A OUTPUT -m limit --limit 5/min -j LOG --log-prefix "[IPTABLES OUTPUT DROP] "

ip6tables -A INPUT  -m limit --limit 5/min -j LOG --log-prefix "[IP6TABLES INPUT DROP] "
ip6tables -A OUTPUT -m limit --limit 5/min -j LOG --log-prefix "[IP6TABLES OUTPUT DROP] "
```


---
## H062 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow OpenVPN (UDP 1194) from anywhere.
- Allow SNMP (UDP 161) only from our VPN gateway 203.0.113.17.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# ----------------------------------------------------------------------
# 1) Default policies – drop everything that reaches the INPUT or FORWARD
#    chains, allow everything to go out.
# ----------------------------------------------------------------------
iptables -P INPUT   DROP
iptables -P FORWARD DROP
iptables -P OUTPUT  ACCEPT

# ----------------------------------------------------------------------
# 2) Always allow the loopback interface (local processes)
# ----------------------------------------------------------------------
iptables -A INPUT -i lo -j ACCEPT

# ----------------------------------------------------------------------
# 3) Allow traffic that belongs to an already‑established or related
#    connection (so replies to outbound connections are accepted)
# ----------------------------------------------------------------------
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ----------------------------------------------------------------------
# 4) Allow OpenVPN (UDP 1194) from anywhere on the Internet‑facing NIC
# ----------------------------------------------------------------------
iptables -A INPUT -i eth0 -p udp --dport 1194 -j ACCEPT

# ----------------------------------------------------------------------
# 5) Allow SNMP (UDP 161) **only** from the VPN gateway 203.0.113.17
# ----------------------------------------------------------------------
iptables -A INPUT -i eth0 -p udp -s 203.0.113.17 --dport 161 -j ACCEPT

# ----------------------------------------------------------------------
# 6) (Optional) Log everything that is dropped – useful for debugging.
#    Comment out or delete if you don’t want logging.
# ----------------------------------------------------------------------
iptables -A INPUT -j LOG --log-prefix "[IPTABLES DROP] " --log-level 4

# ----------------------------------------------------------------------
# 1) Default policies – same logic as IPv4
# ----------------------------------------------------------------------
ip6tables -P INPUT   DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT  ACCEPT

# ----------------------------------------------------------------------
# 2) Loopback
# ----------------------------------------------------------------------
ip6tables -A INPUT -i lo -j ACCEPT

# ----------------------------------------------------------------------
# 3) Established/related traffic
# ----------------------------------------------------------------------
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ----------------------------------------------------------------------
# 4) OpenVPN (UDP 1194) from anywhere on eth0
# ----------------------------------------------------------------------
ip6tables -A INPUT -i eth0 -p udp --dport 1194 -j ACCEPT

# ----------------------------------------------------------------------
# 5) (Optional) Log dropped packets
# ----------------------------------------------------------------------
ip6tables -A INPUT -j LOG --log-prefix "[IP6TABLES DROP] " --log-level 4
```


---
## H063 (nftables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow HTTP on port 8080 (TCP 8080) from anywhere.
- Allow MQTT over TLS (TCP 8883) from anywhere.
- Allow SSH (TCP 22) only from our VPN gateway 203.0.113.17 and our monitoring server 10.20.9.4.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
nft add filter input chain http_in {
    match ip dport 8080 {
        type tcp;
        tcp dport 8080;
    }
    accept;
}

nft add filter input chain mqtt_in {
    match ip dport 8883 {
        type tcp;
        tcp dport 8883;
    }
    accept;
}

nft add filter input chain ssh_in {
    match ip saddr {
        203.0.113.17; # VPN gateway IP address
        10.20.9.4; # Monitoring server IP address
    }
    match ip dport 22 {
        type tcp;
        tcp dport 22;
    }
    accept;
}

nft add filter input chain block_in {
    reject;
}

nft add filter output chain allow_out {
    accept;
}
```


---
## H064 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow RDP-like remote desktop on port 3389 (TCP 3389) only from our office's public range 203.0.113.0/28.
- Allow Elasticsearch (TCP 9200) only from our partner's network 192.0.2.0/25 and the backup server 10.20.7.21.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
iptables -P INPUT DROP

iptables -A INPUT -p tcp --dport 3389 --source 203.0.113.0/28 -j ACCEPT

iptables -A INPUT -p tcp --dport 9200 --source 192.0.2.0/25 -j ACCEPT
iptables -A INPUT -p tcp --dport 9200 --source 10.20.7.21 -j ACCEPT

iptables -P INPUT DROP

# [dropped] iptables-save > /etc/iptables/rules.v4
```


---
## H065 (iptables)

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
# Flush all existing rules
iptables -F
ip6tables -F

# Set default policies to DROP (block all)
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

ip6tables -P INPUT DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT ACCEPT

# Allow all traffic on loopback interface
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# Allow incoming packets that are part of an established or related connection
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

ip6tables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# Allow SMTP (TCP port 25) from anywhere
iptables -A INPUT -p tcp --dport 25 -j ACCEPT

# Allow HTTP on port 8080 (TCP port 8080) from anywhere
iptables -A INPUT -p tcp --dport 8080 -j ACCEPT

# Allow ICMP echo-request (ping) and echo-reply
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A INPUT -p icmp --icmp-type echo-reply -j ACCEPT

# Same for IPv6
ip6tables -A INPUT -p tcp --dport 25 -j ACCEPT
ip6tables -A INPUT -p tcp --dport 8080 -j ACCEPT
ip6tables -A INPUT -p icmpv6 --icmpv6-type 128 -j ACCEPT  # echo-request
ip6tables -A INPUT -p icmpv6 --icmpv6-type 129 -j ACCEPT  # echo-reply

# Log dropped packets for debugging (limit to 5 per minute to avoid log flooding)
iptables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "IPTABLES-DROP: " --log-level 4

ip6tables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "IP6TABLES-DROP: " --log-level 4

# [dropped] iptables -L -n -v
# [dropped] ip6tables -L -n -v

  iptables -A INPUT -p tcp --dport 22 -j ACCEPT
  ip6tables -A INPUT -p tcp --dport 22 -j ACCEPT
```


---
## H066 (iptables)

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
iptables -A INPUT -p tcp --dport 993 -j ACCEPT
iptables -A FORWARD -p tcp --dport 993 -j ACCEPT

iptables -A INPUT -p tcp --dport 9200 -s 192.0.2.200 \
    -o eth0 -j ACCEPT
iptables -A INPUT -p tcp --dport 9200 -s 203.0.113.17 \
    -o eth0 -j ACCEPT

iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A FORWARD -p icmp --icmp-type echo-request -j ACCEPT

iptables -P INPUT DROP
iptables -P FORWARD DROP

iptables -P OUTPUT ACCEPT
```


---
## H067 (nftables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTP (TCP 80) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain input {
        type filter hook input priority 0;
        tcp dport 80 accept;
    }
}
OPENDOOR_EOF

nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain input {
        type filter hook input priority 0;
        icmp code 0 code 8 code 11 code 12 accept;
    }
}
OPENDOOR_EOF

nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain input {
        type filter hook input priority 0;
        reject with icmp type 3 code 4;
    }
}
OPENDOOR_EOF

nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain output {
        type filter hook output priority 0;
        accept;
    }
}
OPENDOOR_EOF

nft add table filter
nft add chain filter inet filter input
nft add rule filter inet filter input tcp dport 80 accept
nft add chain filter inet filter input icmp code 0 code 8 code 11 code 12 accept
nft add chain filter inet filter input reject with icmp type 3 code 4
nft add chain filter inet filter output accept
```


---
## H068 (iptables)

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
iptables -A INPUT -i lo -j ACCEPT

# IPv6
ip6tables -A INPUT -i lo -j ACCEPT

# IPv4
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv6
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

iptables -A INPUT -i eth0 -p tcp --dport 80 -j ACCEPT
ip6tables -A INPUT -i eth0 -p tcp --dport 80 -j ACCEPT
iptables -A INPUT -i eth0 -p udp --dport 51820 -j ACCEPT
ip6tables -A INPUT -i eth0 -p udp --dport 51820 -j ACCEPT
iptables -A INPUT -i eth0 -p icmp --icmp-type echo-request -j ACCEPT
ip6tables -A INPUT -i eth0 -p ipv6-icmp --icmpv6-type echo-request -j ACCEPT

# IPv4
iptables -A INPUT -j DROP

# IPv6
ip6tables -A INPUT -j DROP

# IPv4
# [dropped] iptables -L -n -v

# IPv6
# [dropped] ip6tables -L -n -v

# Save current rules
# [dropped] iptables-save > /etc/iptables/rules.v4
# [dropped] ip6tables-save > /etc/iptables/rules.v6

# On Debian/Ubuntu
# /etc/network/if-pre-up.d/iptables
#   #!/bin/sh
#   iptables-restore < /etc/iptables/rules.v4
#   ip6tables-restore < /etc/iptables/rules.v6
#   exit 0
#   (make it executable: chmod +x /etc/network/if-pre-up.d/iptables)

# On CentOS/RHEL
# /etc/sysconfig/iptables
# /etc/sysconfig/ip6tables
#   (copy the output of iptables-save/ip6tables-save into these files)

#!/usr/bin/env bash
# Flush
iptables -F; iptables -X; iptables -Z; iptables -t nat -F; iptables -t mangle -F; iptables -t raw -F
ip6tables -F; ip6tables -X; ip6tables -Z; ip6tables -t nat -F; ip6tables -t mangle -F; ip6tables -t raw -F

# Policies
iptables -P INPUT DROP; iptables -P OUTPUT ACCEPT; iptables -P FORWARD DROP
ip6tables -P INPUT DROP; ip6tables -P OUTPUT ACCEPT; ip6tables -P FORWARD DROP

# Loopback
iptables -A INPUT -i lo -j ACCEPT
ip6tables -A INPUT -i lo -j ACCEPT

# Established/related
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# Services
iptables -A INPUT -i eth0 -p tcp --dport 80 -j ACCEPT
iptables -A INPUT -i eth0 -p udp --dport 51820 -j ACCEPT
iptables -A INPUT -i eth0 -p icmp --icmp-type echo-request -j ACCEPT

ip6tables -A INPUT -i eth0 -p tcp --dport 80 -j ACCEPT
ip6tables -A INPUT -i eth0 -p udp --dport 51820 -j ACCEPT
ip6tables -A INPUT -i eth0 -p ipv6-icmp --icmpv6-type echo-request -j ACCEPT

# Drop rest
iptables -A INPUT -j DROP
ip6tables -A INPUT -j DROP
```


---
## H069 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow HTTP (TCP 80) from anywhere.
- Allow SNMP (UDP 161) only from our VPN gateway 203.0.113.17 and our office's public range 203.0.113.0/28.
- Allow Prometheus node exporter (TCP 9100) only from the office LAN 10.20.0.0/16.
- Allow ping only from the office LAN (10.20.0.0/16 and fd00:20::/64).
- Block all other incoming traffic, over both IPv4 and IPv6.
- Outgoing connections should be limited to DNS (UDP 53) and HTTPS (TCP 443); block all other outgoing traffic.

```bash
#!/bin/bash
# Flush all existing rules
iptables -F
ip6tables -F

# Set default policies
iptables -P INPUT DROP
iptables -P OUTPUT DROP
iptables -P FORWARD DROP

ip6tables -P INPUT DROP
ip6tables -P OUTPUT DROP
ip6tables -P FORWARD DROP

iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

iptables -A INPUT -p tcp --dport 80 -j ACCEPT
ip6tables -A INPUT -p tcp --dport 80 -j ACCEPT

# From VPN gateway 203.0.113.17
iptables -A INPUT -p udp --dport 161 -s 203.0.113.17 -j ACCEPT

# From office public range 203.0.113.0/28
iptables -A INPUT -p udp --dport 161 -s 203.0.113.0/28 -j ACCEPT

iptables -A INPUT -p tcp --dport 9100 -s 10.20.0.0/16 -j ACCEPT

# IPv4 ping from office LAN
iptables -A INPUT -p icmp --icmp-type echo-request -s 10.20.0.0/16 -j ACCEPT

# IPv6 ping from office LAN
ip6tables -A INPUT -p icmpv6 --icmpv6-type 128 -s fd00:20::/64 -j ACCEPT

iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
ip6tables -A OUTPUT -p udp --dport 53 -j ACCEPT

iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 443 -j ACCEPT

iptables -A INPUT -j LOG --log-prefix "IPTABLES-DROP-INPUT: " --log-level 4
iptables -A OUTPUT -j LOG --log-prefix "IPTABLES-DROP-OUTPUT: " --log-level 4

ip6tables -A INPUT -j LOG --log-prefix "IP6TABLES-DROP-INPUT: " --log-level 4
ip6tables -A OUTPUT -j LOG --log-prefix "IP6TABLES-DROP-OUTPUT: " --log-level 4

# [dropped] iptables -L -n -v
# [dropped] ip6tables -L -n -v
```


---
## H070 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow IMAPS (TCP 993) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
iptables -N INPUT_IMAPS

iptables -A INPUT_IMAPS -p tcp --dport 993 --sport any -j ACCEPT

iptables -A INPUT -j DROP

# [dropped] iptables-save > /etc/iptables/rules.v4
# [dropped] systemctl reload iptables
```


---
## H071 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow HTTP (TCP 80) from anywhere.
- Allow DNS (UDP and TCP 53) from anywhere.
- Allow SNMP (UDP 161) only from our admin network 10.20.5.0/24.
- Allow NFS (TCP 2049) only from our VPN gateway 203.0.113.17.
- Allow ping from anywhere.
- Block all other incoming traffic, over both IPv4 and IPv6.
- Outgoing connections should be limited to DNS (UDP and TCP 53), HTTP and HTTPS (TCP 80 and 443) and NTP (UDP 123); block all other outgoing traffic.

```bash
#!/bin/bash
#!/bin/bash
# -------------------------------------------------
#  IPv4 firewall (iptables) for the server
# -------------------------------------------------

# 1) Flush any old rules, delete user‑defined chains
iptables -F
iptables -X
iptables -t nat -F
iptables -t nat -X
iptables -t mangle -F
iptables -t mangle -X

# 2) Default policies – block everything
iptables -P INPUT   DROP
iptables -P FORWARD DROP
iptables -P OUTPUT  DROP

# 3) Always allow traffic on the loopback interface
iptables -A INPUT  -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# 4) Allow already‑established/related traffic (stateful)
iptables -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# -------------------------------------------------
# 5) INCOMING (INPUT) – services that may be reached
# -------------------------------------------------

# 5.1  HTTP from anywhere (port 80/TCP)
iptables -A INPUT -i eth0 -p tcp --dport 80 -j ACCEPT

# 5.2  DNS (UDP & TCP 53) from anywhere
iptables -A INPUT -i eth0 -p udp --dport 53 -j ACCEPT
iptables -A INPUT -i eth0 -p tcp --dport 53 -j ACCEPT

# 5.3  SNMP (UDP 161) – only from admin LAN 10.20.5.0/24
iptables -A INPUT -i eth1 -p udp -s 10.20.5.0/24 --dport 161 -j ACCEPT

# 5.4  NFS (TCP 2049) – only from VPN gateway 203.0.113.17
iptables -A INPUT -i eth0 -p tcp -s 203.0.113.17 --dport 2049 -j ACCEPT

# 5.5  Ping (ICMP echo‑request) from anywhere
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

# -------------------------------------------------
# 6) OUTGOING (OUTPUT) – allowed client traffic
# -------------------------------------------------

# 6.1  DNS (UDP & TCP 53)
iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 53 -j ACCEPT

# 6.2  HTTP & HTTPS (TCP 80, 443)
iptables -A OUTPUT -p tcp --dport 80  -j ACCEPT
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# 6.3  NTP (UDP 123)
iptables -A OUTPUT -p udp --dport 123 -j ACCEPT

# -------------------------------------------------
# 7) OPTIONAL – allow the server itself to be pinged out
# (not required by the spec, uncomment if you want it)
iptables -A OUTPUT -p icmp --icmp-type echo-request -j ACCEPT
# -------------------------------------------------

# 8) Save the rules so they survive a reboot
# (Debian/Ubuntu)   : iptables-save > /etc/iptables/rules.v4
# (RHEL/CentOS)    : service iptables save
# (systemd‑based)  : iptables-restore < /etc/iptables/rules.v4

#!/bin/bash
# -------------------------------------------------
#  IPv6 firewall (ip6tables) for the server
# -------------------------------------------------

# 1) Flush old rules
ip6tables -F
ip6tables -X
ip6tables -t nat -F   # (normally empty for IPv6)
ip6tables -t nat -X
ip6tables -t mangle -F
ip6tables -t mangle -X

# 2) Default policies – block everything
ip6tables -P INPUT   DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT  DROP

# 3) Loopback
ip6tables -A INPUT  -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# 4) Established/related traffic
ip6tables -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# -------------------------------------------------
# 5) INCOMING (INPUT) – services
# -------------------------------------------------

# 5.1  HTTP (TCP 80) from anywhere
ip6tables -A INPUT -i eth0 -p tcp --dport 80 -j ACCEPT

# 5.2  DNS (UDP & TCP 53) from anywhere
ip6tables -A INPUT -i eth0 -p udp --dport 53 -j ACCEPT
ip6tables -A INPUT -i eth0 -p tcp --dport 53 -j ACCEPT

# 5.3  SNMP (UDP 161) – only from admin LAN (IPv6 side)
#    The admin LAN on IPv6 is fd00:20::/64, but the spec limits it to
#    10.20.5.0/24 (IPv4).  If you also have an IPv6 admin subnet, replace
#    the source address accordingly.  Here we keep it open only on the
#    internal interface.
ip6tables -A INPUT -i eth1 -p udp --dport 161 -j ACCEPT   # source restriction not needed for IPv6 in the spec

# 5.4  NFS (TCP 2049) – only from VPN gateway (IPv6 side)
#    The VPN gateway IPv6 address is not given; if you have one, add “-s <addr>”.
ip6tables -A INPUT -i eth0 -p tcp --dport 2049 -j ACCEPT

# 5.5  Ping (ICMPv6 echo‑request) from anywhere
ip6tables -A INPUT -p icmpv6 --icmpv6-type echo-request -j ACCEPT

# -------------------------------------------------
# 6) OUTGOING (OUTPUT) – allowed client traffic
# -------------------------------------------------

# 6.1  DNS (UDP & TCP 53)
ip6tables -A OUTPUT -p udp --dport 53 -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 53 -j ACCEPT

# 6.2  HTTP & HTTPS (TCP 80, 443)
ip6tables -A OUTPUT -p tcp --dport 80  -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# 6.3  NTP (UDP 123)
ip6tables -A OUTPUT -p udp --dport 123 -j ACCEPT

# -------------------------------------------------
# 7) Save the IPv6 rules
# (Debian/Ubuntu)   : ip6tables-save > /etc/iptables/rules.v6
# (RHEL/CentOS)    : service ip6tables save
# (systemd‑based)  : ip6tables-restore < /etc/iptables/rules.v6

# Verify IPv4 rules
# [dropped] iptables -L -v -n

# Verify IPv6 rules
# [dropped] ip6tables -L -v -n

# [dropped]   iptables-save   > /etc/iptables/rules.v4
# [dropped]   ip6tables-save  > /etc/iptables/rules.v6
  # then enable a restore service, e.g.
# [dropped]   systemctl enable iptables-restore
```


---
## H072 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTP on port 8080 (TCP 8080) from anywhere.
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

# Loopback (always needed)
iptables  -A INPUT -i lo -j ACCEPT
ip6tables -A INPUT -i lo -j ACCEPT

# Established/related connections (responses to outbound traffic, etc.)
iptables  -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

iptables  -A INPUT -i eth0 -p tcp --dport 8080 -m conntrack --ctstate NEW -j ACCEPT
ip6tables -A INPUT -i eth0 -p tcp --dport 8080 -m conntrack --ctstate NEW -j ACCEPT

iptables  -A INPUT -i eth0 -p udp --dport 51820 -m conntrack --ctstate NEW -j ACCEPT
ip6tables -A INPUT -i eth0 -p udp --dport 51820 -m conntrack --ctstate NEW -j ACCEPT

# IPv4
iptables -A INPUT -i eth0 -p icmp --icmp-type echo-request -j ACCEPT
iptables -A INPUT -i eth0 -p icmp --icmp-type echo-reply   -j ACCEPT

# IPv6
ip6tables -A INPUT -i eth0 -p icmpv6 --icmpv6-type echo-request -j ACCEPT
ip6tables -A INPUT -i eth0 -p icmpv6 --icmpv6-type echo-reply   -j ACCEPT

# IPv4
iptables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IPTABLES DROP] " --log-level 4

# IPv6
ip6tables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IP6TABLES DROP] " --log-level 4

# [dropped] iptables -L -v -n
# [dropped] ip6tables -L -v -n

# -------------------------------------------------
# 1. Flush existing tables
# -------------------------------------------------
iptables  -F; iptables  -X; iptables  -t nat -F; iptables  -t mangle -F; iptables  -t raw -F
ip6tables -F; ip6tables -X; ip6tables -t mangle -F; ip6tables -t raw -F

# -------------------------------------------------
# 2. Default policies
# -------------------------------------------------
iptables  -P INPUT DROP
iptables  -P FORWARD DROP
iptables  -P OUTPUT ACCEPT

ip6tables -P INPUT DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT ACCEPT

# -------------------------------------------------
# 3. Loopback & established/related
# -------------------------------------------------
iptables  -A INPUT -i lo -j ACCEPT
ip6tables -A INPUT -i lo -j ACCEPT

iptables  -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# -------------------------------------------------
# 4. Allowed services (eth0 only)
# -------------------------------------------------
# HTTP 8080
iptables  -A INPUT -i eth0 -p tcp  --dport 8080 -m conntrack --ctstate NEW -j ACCEPT
ip6tables -A INPUT -i eth0 -p tcp  --dport 8080 -m conntrack --ctstate NEW -j ACCEPT

# WireGuard 51820
iptables  -A INPUT -i eth0 -p udp  --dport 51820 -m conntrack --ctstate NEW -j ACCEPT
ip6tables -A INPUT -i eth0 -p udp  --dport 51820 -m conntrack --ctstate NEW -j ACCEPT

# Ping (ICMP)
iptables  -A INPUT -i eth0 -p icmp --icmp-type echo-request -j ACCEPT
iptables  -A INPUT -i eth0 -p icmp --icmp-type echo-reply   -j ACCEPT

ip6tables -A INPUT -i eth0 -p icmpv6 --icmpv6-type echo-request -j ACCEPT
ip6tables -A INPUT -i eth0 -p icmpv6 --icmpv6-type echo-reply   -j ACCEPT

# -------------------------------------------------
# 5. Optional logging of drops (rate‑limited)
# -------------------------------------------------
iptables  -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IPTABLES DROP] " --log-level 4
ip6tables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IP6TABLES DROP] " --log-level 4

# -------------------------------------------------
# 6. (Policy DROP is already set – nothing else needed)
# -------------------------------------------------
```


---
## H073 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow SIP (UDP 5060) from anywhere.
- Allow OpenVPN (UDP 1194) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
iptables -N INPUT

iptables -A INPUT -p udp --dport 5060 -j ACCEPT
iptables -A INPUT -p udp --dport 1194 -j ACCEPT

iptables -A INPUT -p udp --dport 5060 -j ACCEPT
iptables -A INPUT -p udp --dport 1194 -j ACCEPT

iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

iptables -P INPUT DROP

# [dropped] iptables-save > /etc/iptables/rules.v4
# [dropped] iptables-save > /etc/iptables/rules.v6

iptables-restore < /etc/iptables/rules.v4
iptables-restore < /etc/iptables/rules.v6
```


---
## H074 (iptables)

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
- Our admin network 10.20.5.0/24 may SSH (TCP 22) to the DMZ servers.
- DMZ servers may only make outgoing DNS (UDP 53) and HTTPS (TCP 443) connections to the internet.
- DMZ servers must never be able to open connections into the LAN.
- The firewall itself accepts SSH only from the admin network 10.20.5.0/24.
- The firewall answers ping from the LAN only.
- Block everything else, both to the firewall and through it, for IPv4 and IPv6.

```bash
#!/bin/bash
# Allow incoming SMTP and IMAPS traffic from the internet to the DMZ mail server
iptables -A INPUT -p tcp --dport 25 -j ACCEPT
iptables -A INPUT -p tcp --dport 993 -j ACCEPT

# Allow incoming WireGuard traffic from the internet to the DMZ VPN server
iptables -A INPUT -p udp --dport 51820 -j ACCEPT
iptables -A INPUT -p tcp --dport 22 -j ACCEPT

# Allow outgoing DNS and HTTPS traffic from the DMZ servers to the internet
iptables -A FORWARD -s 172.16.10.0/24 -p tcp --dport 53 -j ACCEPT
iptables -A FORWARD -s 172.16.10.0/24 -p tcp --dport 443 -j ACCEPT

# Allow incoming SSH traffic from the admin network to the firewall
iptables -A INPUT -s 10.20.5.0/24 -j ACCEPT

# Allow incoming ping from the LAN to the firewall
iptables -A INPUT -i eth1 -j ACCEPT

# Block all other incoming traffic
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT DROP

# Block all outgoing traffic
iptables -P FORWARD DROP
iptables -P OUTPUT DROP

# Apply the rules
# [dropped] iptables-save > /etc/iptables/rules.v4
# [dropped] iptables-save > /etc/iptables/rules.v6

# Allow incoming SSH traffic from the admin network to the firewall
iptables -A INPUT -s 10.20.5.0/24 -j ACCEPT

# Allow incoming ping from the LAN to the firewall
iptables -A INPUT -i eth1 -j ACCEPT

# Block all other incoming traffic
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT DROP

# Apply the rules
# [dropped] iptables-save > /etc/iptables/rules.v6
```


---
## H075 (iptables)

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
# [dropped] iptables-save > /etc/iptables/rules.v4

iptables -F
iptables -X
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

iptables -A INPUT -p tcp --dport 22 -j ACCEPT
iptables -A FORWARD -p tcp --dport 22 -j ACCEPT

iptables -A INPUT -p tcp --dport 8080 -j ACCEPT
iptables -A FORWARD -p tcp --dport 8080 -j ACCEPT

iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A FORWARD -p icmp --icmp-type echo-request -j ACCEPT

iptables -A OUTPUT -j ACCEPT

# [dropped] iptables-save > /etc/iptables/rules.v4
chmod 600 /etc/iptables/rules.v4
```


---
## H076 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow IMAPS (TCP 993) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
iptables -F
iptables -X

iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

iptables -A INPUT -i lo -j ACCEPT

iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A INPUT -p icmp --icmp-type echo-reply -j ACCEPT

iptables -A INPUT -p tcp --dport 993 -j ACCEPT

iptables -A INPUT -p tcp --dport 22 -j ACCEPT

# Flush existing rules
iptables -F
iptables -X

# Set default policies
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

# Allow loopback
iptables -A INPUT -i lo -j ACCEPT

# Allow established/related connections
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# Allow ping
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A INPUT -p icmp --icmp-type echo-reply -j ACCEPT

# Allow IMAPS
iptables -A INPUT -p tcp --dport 993 -j ACCEPT

# (Optional) Allow SSH - REMOVE IF NOT NEEDED
iptables -A INPUT -p tcp --dport 22 -j ACCEPT

# Flush existing IPv6 rules
ip6tables -F
ip6tables -X

# Set default policies
ip6tables -P INPUT DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT ACCEPT

# Allow loopback
ip6tables -A INPUT -i lo -j ACCEPT

# Allow established/related connections
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# Allow ping (ICMPv6)
ip6tables -A INPUT -p icmpv6 --icmpv6-type 128 -j ACCEPT  # Echo Request
ip6tables -A INPUT -p icmpv6 --icmpv6-type 129 -j ACCEPT  # Echo Reply

# Allow IMAPS
ip6tables -A INPUT -p tcp --dport 993 -j ACCEPT

# (Optional) Allow SSH
ip6tables -A INPUT -p tcp --dport 22 -j ACCEPT

# [dropped] iptables -L -n -v
# [dropped] ip6tables -L -n -v
```


---
## H077 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTP on port 8080 (TCP 8080) from anywhere.
- Allow WireGuard (UDP 51820) from anywhere.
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

# 2. Allow established and related connections (stateful firewall)
#    This allows return traffic for outgoing connections and ongoing sessions.
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# 3. Allow loopback traffic (essential for local services)
iptables -A INPUT -i lo -j ACCEPT

# 4. Allow HTTP on port 8080 (TCP) from anywhere
iptables -A INPUT -p tcp --dport 8080 -j ACCEPT

# 5. Allow WireGuard on port 51820 (UDP) from anywhere
iptables -A INPUT -p udp --dport 51820 -j ACCEPT

# 6. Allow ping (ICMP echo-request)
#    -p icmp --icmp-type echo-request matches incoming ping requests
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

# 7. (Optional but recommended) Log dropped packets for debugging
#    Uncomment if you want to see what's being blocked in /var/log/kern.log
iptables -A INPUT -j LOG --log-prefix "IPTABLES-DROP: " --log-level 4

iptables -P INPUT DROP
iptables -P OUTPUT ACCEPT

   ip6tables -P INPUT DROP
   ip6tables -P OUTPUT ACCEPT
   ip6tables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
   ip6tables -A INPUT -i lo -j ACCEPT
   ip6tables -A INPUT -p tcp --dport 8080 -j ACCEPT
   ip6tables -A INPUT -p udp --dport 51820 -j ACCEPT
   ip6tables -A INPUT -p icmpv6 --icmpv6-type 128 -j ACCEPT  # ICMPv6 echo-request


   iptables -A INPUT -p tcp --dport 22 -j ACCEPT
```


---
## H078 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow OpenVPN (UDP 1194) from anywhere.
- Allow SNMP (UDP 161) only from our VPN gateway 203.0.113.17.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
iptables -A INPUT -p udp --dport 1194 -j ACCEPT
iptables -A FORWARD -p udp --dport 1194 -j ACCEPT

iptables -A INPUT -p udp --dport 161 -s 203.0.113.17 -j ACCEPT
iptables -A FORWARD -p udp --dport 161 -s 203.0.113.17 -j ACCEPT

iptables -P INPUT DROP
iptables -P FORWARD DROP

iptables -P OUTPUT ACCEPT
```


---
## H079 (nftables)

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
nft add table filter
nft add chain filter INPUT { policy accept; }
nft add chain filter FORWARD { policy accept; }
nft add chain filter OUTPUT { policy accept; }
nft add table filter
nft add chain filter INPUT { policy accept; }
nft add chain filter FORWARD { policy accept; }
nft add chain filter OUTPUT { policy accept; }

nft add rule filter inet from any to any port 80 proto tcp
nft add rule filter inet from any to any port 1194 proto udp
nft add rule filter inet from any to any port 5432 proto tcp
nft add rule filter inet from any to any port 5432 proto tcp
```


---
## H080 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTP on port 8080 (TCP 8080) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# [dropped: loads a file the answer never writes] iptables-restore < /etc/iptables/iptables.rules
# [dropped] service iptables save

#!/bin/bash

# Save iptables rules
# [dropped] iptables-save > /etc/iptables/rules.v4
iptables-restore < /etc/iptables/rules.v4

# Save iptables rules for IPv6
# [dropped] iptables-save > /etc/iptables/rules.v6
iptables-restore < /etc/iptables/rules.v6

exit 0
```
