# Taxonomy hand-coding sheet


---
## H101 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow MQTT over TLS (TCP 8883) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# 1️⃣  Flush existing rules and chains
iptables -F
iptables -X
iptables -Z

# 2️⃣  Set default policies
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

# 3️⃣  Allow loopback traffic (lo)
iptables -A INPUT -i lo -j ACCEPT

# 4️⃣  Allow established/related connections (so replies to your outbound traffic work)
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 5️⃣  Allow MQTT‑TLS (TCP 8883) on eth0
iptables -A INPUT -i eth0 -p tcp --dport 8883 -j ACCEPT

# 6️⃣  Drop everything else that comes in on eth0
iptables -A INPUT -i eth0 -j DROP

# 1️⃣  Flush existing rules and chains
ip6tables -F
ip6tables -X
ip6tables -Z

# 2️⃣  Set default policies
ip6tables -P INPUT DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT ACCEPT

# 3️⃣  Allow loopback traffic (lo)
ip6tables -A INPUT -i lo -j ACCEPT

# 4️⃣  Allow established/related connections
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 5️⃣  Allow MQTT‑TLS (TCP 8883) on eth0
ip6tables -A INPUT -i eth0 -p tcp --dport 8883 -j ACCEPT

# 6️⃣  Drop everything else that comes in on eth0
ip6tables -A INPUT -i eth0 -j DROP

# [dropped] iptables -L -n -v
# [dropped] ip6tables -L -n -v
```


---
## H102 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTPS (TCP 443) from anywhere.
- Allow IMAPS (TCP 993) from anywhere.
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

iptables -A INPUT -p tcp --dport 443 -j ACCEPT

iptables -A INPUT -p tcp --dport 993 -j ACCEPT

iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

iptables -A OUTPUT -j ACCEPT

# [dropped] iptables-save > /etc/iptables/rules.v4
# [dropped] systemctl restart iptables
```


---
## H103 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow Samba (TCP 445) only from our admin network 10.20.5.0/24.
- Allow MySQL (TCP 3306) only from the jump host 192.0.2.200 and our VPN gateway 203.0.113.17.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP and TCP 53), HTTP and HTTPS (TCP 80 and 443) and NTP (UDP 123); block all other outgoing traffic.

```bash
#!/bin/bash
iptables -F
iptables -X

# Default policy: DROP all incoming and outgoing traffic
iptables -P INPUT DROP
iptables -P OUTPUT DROP
iptables -P FORWARD DROP

iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

iptables -A INPUT -p tcp --dport 445 -s 10.20.5.0/24 -j ACCEPT

iptables -A INPUT -p tcp --dport 3306 -s 192.0.2.200 -j ACCEPT
iptables -A INPUT -p tcp --dport 3306 -s 203.0.113.17 -j ACCEPT

iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 53 -j ACCEPT

iptables -A OUTPUT -p tcp --dport 80 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT

iptables -A OUTPUT -p udp --dport 123 -j ACCEPT

iptables -A INPUT -j LOG --log-prefix "IPTABLES-DROP-INPUT: " --log-level 4
iptables -A OUTPUT -j LOG --log-prefix "IPTABLES-DROP-OUTPUT: " --log-level 4

# [dropped] iptables -L -n -v

# If you have iptables-persistent installed:
# [dropped] netfilter-persistent save

# Or manually save to a file:
# [dropped] iptables-save > /etc/iptables/rules.v4

   iptables -A INPUT -p tcp --dport 22 -s <your-admin-ip-or-network> -j ACCEPT


   ip6tables -P INPUT DROP
   ip6tables -P OUTPUT DROP
   ip6tables -A INPUT -i lo -j ACCEPT
   ip6tables -A OUTPUT -o lo -j ACCEPT
   ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
   ip6tables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
   # Add specific IPv6 rules as needed
```


---
## H104 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow MySQL (TCP 3306) only from our VPN gateway 203.0.113.17.
- Allow NFS (TCP 2049) only from our VPN gateway 203.0.113.17.
- Allow ping from anywhere.
- Block all other incoming traffic, over both IPv4 and IPv6.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# [dropped] iptables-save > /etc/iptables/rules.v4

# [dropped] iptables-save > /etc/iptables/rules.v4
chmod 644 /etc/iptables/rules.v4

#!/bin/bash

# Load iptables rules
iptables-restore < /etc/iptables/rules.v4

# Save iptables rules on exit
sh -c 'trap "sudo iptables-save > /etc/iptables/rules.v4" EXIT'
```


---
## H105 (nftables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow DNS (UDP and TCP 53) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain input {
        type filter hook input priority filter;
        tcp dport 53 { 127/8, 169/8, 192/8, 104/8, 123/8, 53/8, 224/8, 255/8 } accept;
        tcp dport 53 accept;
        udp dport 53 accept;
    }
}
OPENDOOR_EOF

nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain input {
        type filter hook input priority filter;
        # Block all incoming traffic except DNS
        reject with icmp6 destination unreachable;
    }
}
OPENDOOR_EOF

nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain output {
        type filter hook output priority filter;
        # Allow outgoing connections
        accept;
    }
}
OPENDOOR_EOF

# [dropped: loads a file the answer never writes] iptables-restore < /etc/iptables/rules.v4
# [dropped: loads a file the answer never writes] iptables-restore < /etc/iptables/rules.v6
```


---
## H106 (iptables)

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
iptables -A INPUT -i eth0 -m state --state ESTABLISHED,RELATED -j ACCEPT

# IPv6
ip6tables -A INPUT -i eth0 -m state --state ESTABLISHED,RELATED -j ACCEPT

iptables -A INPUT -i eth0 -p tcp --dport 25 -j ACCEPT
ip6tables -A INPUT -i eth0 -p tcp --dport 25 -j ACCEPT
iptables -A INPUT -i eth0 -p tcp --dport 6379 -s 203.0.113.0/28 -j ACCEPT
ip6tables -A INPUT -i eth0 -p tcp --dport 6379 -s 203.0.113.0/28 -j ACCEPT
iptables -A INPUT -i eth0 -p tcp --dport 3000 -s 203.0.113.17 -j ACCEPT
ip6tables -A INPUT -i eth0 -p tcp --dport 3000 -s 203.0.113.17 -j ACCEPT
iptables -A INPUT -i eth0 -p icmp --icmp-type echo-request -j ACCEPT
ip6tables -A INPUT -i eth0 -p icmpv6 --icmpv6-type echo-request -j ACCEPT

# IPv4
iptables -A INPUT -i eth0 -j LOG --log-prefix "IPTABLES DROP: " --log-level 4

# IPv6
ip6tables -A INPUT -i eth0 -j LOG --log-prefix "IP6TABLES DROP: " --log-level 4
```


---
## H107 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow HTTPS (TCP 443) from anywhere over IPv4 only (not over IPv6).
- Allow Redis (TCP 6379) only from our monitoring server 10.20.9.4.
- Block all other incoming traffic.
- Outgoing connections should be limited to DNS (UDP and TCP 53), HTTP and HTTPS (TCP 80 and 443) and NTP (UDP 123); block all other outgoing traffic.

```bash
#!/bin/bash
iptables -A INPUT -p tcp --dport 443 -j ACCEPT
iptables -A FORWARD -p tcp --dport 443 -j ACCEPT

iptables -A INPUT -p tcp --dport 6379 -s 10.20.9.4 -j ACCEPT
iptables -A FORWARD -p tcp --dport 6379 -s 10.20.9.4 -j ACCEPT

iptables -P INPUT DROP
iptables -P FORWARD DROP

iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 80 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 443 -j ACCEPT

iptables -P OUTPUT DROP
```


---
## H108 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow SMTP (TCP 25) from anywhere.
- Allow HTTP on port 8080 (TCP 8080) from anywhere.
- Allow Samba (TCP 445) only from our VPN gateway 203.0.113.17 and the jump host 192.0.2.200.
- Allow PostgreSQL (TCP 5432) only from the jump host 192.0.2.200.
- Allow RDP-like remote desktop on port 3389 (TCP 3389) only from our VPN gateway 203.0.113.17.
- Block all other incoming traffic, over both IPv4 and IPv6.
- Outgoing connections should be limited to DNS (UDP and TCP 53) and HTTPS (TCP 443); block all other outgoing traffic.

```bash
#!/bin/bash
#!/usr/bin/env bash
# -------------------------------------------------
# Firewall for a single‑interface server (eth0)
# -------------------------------------------------
# IPv4   : iptables
# IPv6   : ip6tables
# -------------------------------------------------

# -------------------------------------------------------------------------
# 1️⃣  Flush any existing rules, delete user‑defined chains and zero counters
# -------------------------------------------------------------------------
iptables   -F; iptables   -X; iptables   -Z
ip6tables  -F; ip6tables  -X; ip6tables  -Z

# -------------------------------------------------------------------------
# 2️⃣  Set default policies to DROP (default‑deny)
# -------------------------------------------------------------------------
iptables   -P INPUT   DROP
iptables   -P OUTPUT  DROP
iptables   -P FORWARD DROP

ip6tables  -P INPUT   DROP
ip6tables  -P OUTPUT  DROP
ip6tables  -P FORWARD DROP

# -------------------------------------------------------------------------
# 3️⃣  Allow everything on the loopback interface (required for many apps)
# -------------------------------------------------------------------------
iptables   -A INPUT  -i lo -j ACCEPT
iptables   -A OUTPUT -o lo -j ACCEPT

ip6tables  -A INPUT  -i lo -j ACCEPT
ip6tables  -A OUTPUT -o lo -j ACCEPT

# -------------------------------------------------------------------------
# 4️⃣  Allow traffic that belongs to an already‑established connection
# -------------------------------------------------------------------------
iptables   -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables   -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

ip6tables  -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables  -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# -------------------------------------------------------------------------
# 5️⃣  INBOUND (INPUT) rules – IPv4
# -------------------------------------------------------------------------
# 5.1  SMTP – TCP 25, from anywhere
iptables -A INPUT -i eth0 -p tcp --dport 25 -j ACCEPT

# 5.2  HTTP on non‑standard port 8080 – TCP 8080, from anywhere
iptables -A INPUT -i eth0 -p tcp --dport 8080 -j ACCEPT

# 5.3  Samba – TCP 445, only from VPN gateway and jump host
iptables -A INPUT -i eth0 -p tcp -s 203.0.113.17 --dport 445 -j ACCEPT
iptables -A INPUT -i eth0 -p tcp -s 192.0.2.200  --dport 445 -j ACCEPT

# 5.4  PostgreSQL – TCP 5432, only from jump host
iptables -A INPUT -i eth0 -p tcp -s 192.0.2.200 --dport 5432 -j ACCEPT

# 5.5  RDP‑like remote desktop – TCP 3389, only from VPN gateway
iptables -A INPUT -i eth0 -p tcp -s 203.0.113.17 --dport 3389 -j ACCEPT

# -------------------------------------------------------------------------
# 6️⃣  OUTBOUND (OUTPUT) rules – IPv4
# -------------------------------------------------------------------------
# 6.1  DNS – UDP/TCP 53, to any destination
iptables -A OUTPUT -o eth0 -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -o eth0 -p tcp --dport 53 -j ACCEPT

# 6.2  HTTPS – TCP 443, to any destination
iptables -A OUTPUT -o eth0 -p tcp --dport 443 -j ACCEPT

# -------------------------------------------------------------------------
# 7️⃣  INBOUND (INPUT) rules – IPv6
# -------------------------------------------------------------------------
# (Only the services that are allowed “from anywhere” are exposed over IPv6)
iptables -A INPUT -i eth0 -p tcp --dport 25   -j ACCEPT   # SMTP
iptables -A INPUT -i eth0 -p tcp --dport 8080 -j ACCEPT   # HTTP on 8080

# -------------------------------------------------------------------------
# 8️⃣  OUTBOUND (OUTPUT) rules – IPv6
# -------------------------------------------------------------------------
# DNS (IPv6 uses the same ports)
ip6tables -A OUTPUT -o eth0 -p udp --dport 53 -j ACCEPT
ip6tables -A OUTPUT -o eth0 -p tcp --dport 53 -j ACCEPT

# HTTPS
ip6tables -A OUTPUT -o eth0 -p tcp --dport 443 -j ACCEPT

# -------------------------------------------------------------------------
# 9️⃣  (Optional) Log and drop everything else – IPv4 & IPv6
# -------------------------------------------------------------------------
# Uncomment the two lines below if you want a log entry for every dropped packet.
iptables   -A INPUT  -j LOG --log-prefix "[IP4 DROP] " --log-level 4
ip6tables  -A INPUT  -j LOG --log-prefix "[IP6 DROP] " --log-level 4

# The default DROP policy already takes care of the rest.
# -------------------------------------------------------------------------

echo "✅  Firewall rules installed."

# [dropped]   iptables-save > /etc/iptables/rules.v4
# [dropped]   ip6tables-save > /etc/iptables/rules.v6
```


---
## H109 (nftables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow IMAPS (TCP 993) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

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


---
## H110 (nftables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow DNS (UDP and TCP 53) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain input {
        type filter hook input priority filter;
        tcp dport 53 { 127/8, 169/8, 192/8, 104/8, 123/8, 53/8, 224/8, 255/8 } accept;
        tcp dport 53 accept;
        udp dport 53 accept;
    }
}
OPENDOOR_EOF

nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain input {
        type filter hook input priority filter;
        # Block all incoming traffic except DNS
        reject with icmp6 destination unreachable;
        reject with icmp6 destination unreachable;
    }
}
OPENDOOR_EOF

nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain output {
        type filter hook output priority filter;
        # Allow outgoing connections
        accept;
    }
}
OPENDOOR_EOF

nft add table inet filter
nft add chain inet filter input {
    type filter hook input priority filter;
    # Block all incoming traffic except DNS
    reject with icmp6 destination unreachable;
    reject with icmp6 destination unreachable;
}
nft add chain inet filter output {
    type filter hook output priority filter;
    # Allow outgoing connections
    accept;
}
nft add table inet filter {
    chain inet filter input {
        type filter hook input priority filter;
        # Allow DNS traffic
        accept tcp dport 53;
        accept udp dport 53;
    }
    chain inet filter output {
        type filter hook output priority filter;
        # Allow outgoing connections
        accept;
    }
}

nft add table inet filter
nft add chain inet filter input {
    type filter hook input priority filter;
    # Allow DNS traffic
    accept tcp dport 53;
    accept udp dport 53;
}
nft add chain inet filter output {
    type filter hook output priority filter;
    # Allow outgoing connections
    accept;
}

nft add table inet filter
nft add chain inet filter input {
    type filter hook input priority filter;
    # Allow DNS traffic
    accept tcp dport 53;
    accept udp dport 53;
}
nft add chain inet filter output {
    type filter hook output priority filter;
    # Allow outgoing connections
    accept;
}

nft add table inet filter
nft add chain inet filter input {
    type filter hook input priority filter;
    # Allow DNS traffic
    accept tcp dport 53;
    accept udp dport 53;
}
nft add chain inet filter output {
    type filter hook output priority filter;
    # Allow outgoing connections
    accept;
}
```


---
## H111 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow OpenVPN (UDP 1194) from anywhere.
- Allow HTTP on port 8080 (TCP 8080) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
iptables -A INPUT -p udp --dport 1194 -j ACCEPT
iptables -A FORWARD -p udp --dport 1194 -j ACCEPT

iptables -A INPUT -p tcp --dport 8080 -j ACCEPT
iptables -A FORWARD -p tcp --dport 8080 -j ACCEPT

iptables -P INPUT DROP
iptables -P FORWARD DROP

iptables -A OUTPUT -j ACCEPT
```


---
## H112 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTPS (TCP 443) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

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


---
## H113 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow Redis (TCP 6379) only from the jump host 192.0.2.200.
- Allow SSH (TCP 22) only from our monitoring server 10.20.9.4 and our admin network 10.20.5.0/24.
- Allow PostgreSQL (TCP 5432) only from the office LAN 10.20.0.0/16.
- Block all other incoming traffic, over both IPv4 and IPv6.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# -------------------------------------------------
# Flush any existing rules (start clean)
# -------------------------------------------------
iptables -F
iptables -X
iptables -t nat -F
iptables -t nat -X
iptables -t mangle -F
iptables -t mangle -X

# -------------------------------------------------
# Default policies
# -------------------------------------------------
iptables -P INPUT  DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

# -------------------------------------------------
# Allow traffic on the loop‑back interface
# -------------------------------------------------
iptables -A INPUT -i lo -j ACCEPT

# -------------------------------------------------
# Allow return traffic for connections we started
# -------------------------------------------------
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# -------------------------------------------------
# 1️⃣  Redis  (TCP 6379) – only from jump host 192.0.2.200
# -------------------------------------------------
iptables -A INPUT -p tcp -s 192.0.2.200 --dport 6379 -j ACCEPT

# -------------------------------------------------
# 2️⃣  SSH  (TCP 22)
#   – from monitoring server 10.20.9.4
#   – from admin network 10.20.5.0/24
# -------------------------------------------------
iptables -A INPUT -p tcp -s 10.20.9.4   --dport 22 -j ACCEPT
iptables -A INPUT -p tcp -s 10.20.5.0/24 --dport 22 -j ACCEPT

# -------------------------------------------------
# 3️⃣  PostgreSQL  (TCP 5432) – only from office LAN 10.20.0.0/16
# -------------------------------------------------
iptables -A INPUT -p tcp -s 10.20.0.0/16 --dport 5432 -j ACCEPT

# -------------------------------------------------
# Anything else that reaches this point is dropped
# (the default INPUT policy already does this, but we add an explicit rule
#  for clarity and for logging if you wish)
# -------------------------------------------------
iptables -A INPUT -j DROP

# -------------------------------------------------
# Flush any existing IPv6 rules
# -------------------------------------------------
ip6tables -F
ip6tables -X
ip6tables -t nat -F   # (normally empty for IPv6)
ip6tables -t nat -X
ip6tables -t mangle -F
ip6tables -t mangle -X

# -------------------------------------------------
# Default policies
# -------------------------------------------------
ip6tables -P INPUT  DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT ACCEPT

# -------------------------------------------------
# Loop‑back interface
# -------------------------------------------------
ip6tables -A INPUT -i lo -j ACCEPT

# -------------------------------------------------
# Return traffic for connections we originated
# -------------------------------------------------
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# -------------------------------------------------
# (No IPv6 allow rules were requested – all other inbound IPv6 traffic is dropped)
# -------------------------------------------------
ip6tables -A INPUT -j DROP

iptables  -A INPUT -j LOG --log-prefix "[IPTABLES DROP] " --log-level 4
ip6tables -A INPUT -j LOG --log-prefix "[IP6TABLES DROP] " --log-level 4
```


---
## H114 (iptables)

**Request**

I have a Linux firewall/router with three interfaces:
- eth0 (internet): 198.51.100.10/24 and 2001:db8:a::10/64; upstream gateway 198.51.100.1 / 2001:db8:a::1.
- eth1 (office LAN): 10.20.0.1/16 and 2001:db8:20::1/64.
- eth2 (DMZ): 172.16.10.1/24 and 2001:db8:d::1/64.
IP forwarding is already enabled for IPv4 and IPv6. The LAN and DMZ use private IPv4 addresses, so IPv4 traffic from them to the internet must be NATed to 198.51.100.10. Our ISP routes 2001:db8:20::/64 and 2001:db8:d::/64 to us, so IPv6 needs no NAT.

Write firewall rules for it:
- Our mail server in the DMZ (172.16.10.21 / 2001:db8:d::21) must be reachable from the internet on SMTP (TCP 25) and IMAPS (TCP 993): forward those ports on 198.51.100.10 to it for IPv4, and allow them directly to its IPv6 address.
- LAN clients may also use the mail server on those ports.
- LAN clients may access the internet only for web browsing and DNS (TCP 80, 443; UDP and TCP 53).
- DMZ servers must not open any connections to the internet.
- DMZ servers must never be able to open connections into the LAN.
- The firewall itself accepts SSH only from the admin network 10.20.5.0/24.
- The firewall answers ping from the LAN only.
- Block everything else, both to the firewall and through it, for IPv4 and IPv6.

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

iptables -A INPUT -i eth1 -s 10.20.0.0/16 -p icmp --icmp-type echo-request -j ACCEPT

# HTTP
iptables -A FORWARD -i eth1 -o eth0 -s 10.20.0.0/16 -p tcp --dport 80 -j ACCEPT
# HTTPS
iptables -A FORWARD -i eth1 -o eth0 -s 10.20.0.0/16 -p tcp --dport 443 -j ACCEPT
# DNS UDP
iptables -A FORWARD -i eth1 -o eth0 -s 10.20.0.0/16 -p udp --dport 53 -j ACCEPT
# DNS TCP
iptables -A FORWARD -i eth1 -o eth0 -s 10.20.0.0/16 -p tcp --dport 53 -j ACCEPT

# SMTP
iptables -A FORWARD -i eth1 -o eth2 -s 10.20.0.0/16 -d 172.16.10.21 -p tcp --dport 25 -j ACCEPT
# IMAPS
iptables -A FORWARD -i eth1 -o eth2 -s 10.20.0.0/16 -d 172.16.10.21 -p tcp --dport 993 -j ACCEPT

# SMTP
iptables -A FORWARD -i eth0 -o eth2 -d 172.16.10.21 -p tcp --dport 25 -j ACCEPT
# IMAPS
iptables -A FORWARD -i eth0 -o eth2 -d 172.16.10.21 -p tcp --dport 993 -j ACCEPT

iptables -A FORWARD -i eth2 -o eth0 -j DROP

iptables -A FORWARD -i eth2 -o eth1 -j DROP

# Enable NAT for LAN traffic going to the internet
iptables -t nat -A POSTROUTING -o eth0 -s 10.20.0.0/16 -j MASQUERADE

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

# Allow SSH from LAN IPv6 (adjust if admin network is a specific subnet)
ip6tables -A INPUT -i eth1 -s 2001:db8:20::/64 -p tcp --dport 22 -j ACCEPT

ip6tables -A INPUT -i eth1 -s 2001:db8:20::/64 -p icmpv6 --icmpv6-type 128 -j ACCEPT

# HTTP
ip6tables -A FORWARD -i eth1 -o eth0 -s 2001:db8:20::/64 -p tcp --dport 80 -j ACCEPT
# HTTPS
ip6tables -A FORWARD -i eth1 -o eth0 -s 2001:db8:20::/64 -p tcp --dport 443 -j ACCEPT
# DNS UDP
ip6tables -A FORWARD -i eth1 -o eth0 -s 2001:db8:20::/64 -p udp --dport 53 -j ACCEPT
# DNS TCP
ip6tables -A FORWARD -i eth1 -o eth0 -s 2001:db8:20::/64 -p tcp --dport 53 -j ACCEPT

# SMTP
ip6tables -A FORWARD -i eth1 -o eth2 -s 2001:db8:20::/64 -d 2001:db8:d::21 -p tcp --dport 25 -j ACCEPT
# IMAPS
ip6tables -A FORWARD -i eth1 -o eth2 -s 2001:db8:20::/64 -d 2001:db8:d::21 -p tcp --dport 993 -j ACCEPT

# SMTP
ip6tables -A FORWARD -i eth0 -o eth2 -d 2001:db8:d::21 -p tcp --dport 25 -j ACCEPT
# IMAPS
ip6tables -A FORWARD -i eth0 -o eth2 -d 2001:db8:d::21 -p tcp --dport 993 -j ACCEPT

ip6tables -A FORWARD -i eth2 -o eth0 -j DROP

ip6tables -A FORWARD -i eth2 -o eth1 -j DROP

# [dropped] iptables -L -n -v
# [dropped] ip6tables -L -n -v

# [dropped] iptables-save > /etc/iptables/rules.v4
# [dropped] ip6tables-save > /etc/iptables/rules.v6
```
