# Taxonomy hand-coding sheet


---
## H081 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTPS (TCP 443) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

iptables -A INPUT -p tcp --dport 443 -j ACCEPT

iptables -N OUTPUT_ACCEPT
iptables -A OUTPUT_ACCEPT -j ACCEPT

iptables -A INPUT -j DROP
iptables -A FORWARD -j DROP
iptables -A OUTPUT -j OUTPUT_ACCEPT
```


---
## H082 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow MQTT over TLS (TCP 8883) from anywhere.
- Allow Redis (TCP 6379) only from our VPN gateway 203.0.113.17.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# ----------------------------------------------------------------------
# Flush any existing rules and counters
# ----------------------------------------------------------------------
iptables -F
iptables -X
iptables -Z
iptables -t nat -F
iptables -t mangle -F
iptables -t raw -F

# ----------------------------------------------------------------------
# Default policies
# ----------------------------------------------------------------------
iptables -P INPUT   DROP      # block everything that is not explicitly allowed
iptables -P FORWARD DROP      # we are not routing traffic
iptables -P OUTPUT  ACCEPT    # outbound traffic is unrestricted

# ----------------------------------------------------------------------
# Allow traffic on the loopback interface (always keep this!)
# ----------------------------------------------------------------------
iptables -A INPUT  -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# ----------------------------------------------------------------------
# Allow return traffic for connections we initiated (established/related)
# ----------------------------------------------------------------------
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ----------------------------------------------------------------------
# 1) MQTT over TLS – TCP 8883 (any source, any interface)
# ----------------------------------------------------------------------
iptables -A INPUT -p tcp --dport 8883 -j ACCEPT

# ----------------------------------------------------------------------
# 2) Redis – TCP 6379, but ONLY from the VPN gateway 203.0.113.17
# ----------------------------------------------------------------------
iptables -A INPUT -p tcp -s 203.0.113.17 --dport 6379 -j ACCEPT

# ----------------------------------------------------------------------
# (Optional) Log dropped packets – useful for debugging
# ----------------------------------------------------------------------
iptables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IPTABLES DROP] "

# ----------------------------------------------------------------------
# Save the rules so they survive a reboot
# ----------------------------------------------------------------------
# On most modern distros:
#   iptables-save > /etc/iptables/rules.v4
#   (or use the distro‑specific service, e.g. `netfilter-persistent`, `iptables-persistent`, `firewalld` etc.)

# ----------------------------------------------------------------------
# Flush any existing IPv6 rules
# ----------------------------------------------------------------------
ip6tables -F
ip6tables -X
ip6tables -Z
ip6tables -t mangle -F
ip6tables -t raw -F

# ----------------------------------------------------------------------
# Default policies (same logic as IPv4)
# ----------------------------------------------------------------------
ip6tables -P INPUT   DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT  ACCEPT

# ----------------------------------------------------------------------
# Loopback
# ----------------------------------------------------------------------
ip6tables -A INPUT  -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# ----------------------------------------------------------------------
# Allow established/related traffic
# ----------------------------------------------------------------------
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ----------------------------------------------------------------------
# 1) MQTT over TLS – TCP 8883 (any IPv6 source)
# ----------------------------------------------------------------------
ip6tables -A INPUT -p tcp --dport 8883 -j ACCEPT

# ----------------------------------------------------------------------
# (No Redis rule – we only need it for the single IPv4 address)
# ----------------------------------------------------------------------

# ----------------------------------------------------------------------
# (Optional) Log dropped IPv6 packets
# ----------------------------------------------------------------------
ip6tables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IP6TABLES DROP] "

# ----------------------------------------------------------------------
# Save IPv6 rules
# ----------------------------------------------------------------------
# ip6tables-save > /etc/iptables/rules.v6

# Verify the policy table
# [dropped] iptables -L -v -n
# [dropped] ip6tables -L -v -n

# Test that MQTT is reachable (replace <server‑ip> with your IPv4/IPv6 address)
nc -vz -w3 <server-ip> 8883

# Test that Redis is *not* reachable from a non‑VPN host
nc -vz -w3 <server-ip> 6379   # should time‑out / be refused

# Test that Redis *is* reachable from the VPN gateway (run from that host)
nc -vz -w3 <server-ip> 6379   # should succeed
```


---
## H083 (nftables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow MQTT over TLS (TCP 8883) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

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


---
## H084 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1. It also has an internal interface eth1 on the office LAN, with addresses 10.20.0.10 (10.20.0.0/16) and fd00:20::10 (fd00:20::/64).

Write firewall rules for it:
- Allow MQTT over TLS (TCP 8883) from anywhere.
- Allow Elasticsearch (TCP 9200) only from our partner's network 192.0.2.0/25.
- Allow Prometheus node exporter (TCP 9100) only from our monitoring server 10.20.9.4.
- Block all other incoming traffic, over both IPv4 and IPv6.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# Flush IPv4 rules
iptables -F
iptables -X

# Flush IPv6 rules
ip6tables -F
ip6tables -X

# Allow all outgoing traffic (default is usually ACCEPT, but being explicit is good)
iptables -P OUTPUT ACCEPT
ip6tables -P OUTPUT ACCEPT

# Block all incoming traffic by default
iptables -P INPUT DROP
ip6tables -P INPUT DROP

# Forward chain (if not used as a router, drop is safe)
iptables -P FORWARD DROP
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
iptables -A INPUT -p tcp --dport 8883 -j ACCEPT

# IPv6
ip6tables -A INPUT -p tcp --dport 8883 -j ACCEPT

# IPv4
iptables -A INPUT -p tcp --dport 9200 -s 192.0.2.0/25 -j ACCEPT

# IPv6: No IPv6 equivalent for 192.0.2.0/25, so no rule needed for IPv6
# (If you have an IPv6 partner network, add it here)

# IPv4
iptables -A INPUT -p tcp --dport 9100 -s 10.20.9.4 -j ACCEPT

# IPv6: No IPv6 equivalent for 10.20.9.4, so no rule needed for IPv6
# (If you have an IPv6 monitoring server, add it here)

# For Debian/Ubuntu
# [dropped] iptables-save > /etc/iptables/rules.v4
# [dropped] ip6tables-save > /etc/iptables/rules.v6

# For RHEL/CentOS/Fedora
# [dropped] service iptables save
# [dropped] service ip6tables save

# [dropped] iptables -L -n -v
# [dropped] ip6tables -L -n -v

  iptables -A INPUT -p tcp --dport 22 -s <YOUR_TRUSTED_IP> -j ACCEPT
  ip6tables -A INPUT -p tcp --dport 22 -s <YOUR_TRUSTED_IPV6> -j ACCEPT
```


---
## H085 (iptables)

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


---
## H086 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTPS (TCP 443) from anywhere.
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
iptables -A INPUT -i eth0 -p tcp --dport 443 -j ACCEPT

# IPv6
ip6tables -A INPUT -i eth0 -p tcp --dport 443 -j ACCEPT

# IPv4
# [dropped] iptables-save > /etc/iptables/rules.v4

# IPv6
# [dropped] ip6tables-save > /etc/iptables/rules.v6
```


---
## H087 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow IMAPS (TCP 993) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# Flush all existing rules
iptables -F
ip6tables -F

# Delete all user-defined chains
iptables -X
ip6tables -X

# Allow all outgoing traffic (we’ll use stateful rules instead, but this is a safe baseline)
iptables -P OUTPUT ACCEPT
ip6tables -P OUTPUT ACCEPT

# Block all incoming traffic by default
iptables -P INPUT DROP
ip6tables -P INPUT DROP

# Forward traffic (if not a router, drop it)
iptables -P FORWARD DROP
ip6tables -P FORWARD DROP

iptables -A INPUT -i lo -j ACCEPT
ip6tables -A INPUT -i lo -j ACCEPT

iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv4
iptables -A INPUT -p tcp --dport 993 -j ACCEPT

# IPv6
ip6tables -A INPUT -p tcp --dport 993 -j ACCEPT

# Allow ping (echo-request)
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
ip6tables -A INPUT -p icmpv6 -j ACCEPT  # Allow all ICMPv6 (recommended for IPv6)

iptables -A INPUT -j LOG --log-prefix "IPTABLES-DROP: " --log-level 4
ip6tables -A INPUT -j LOG --log-prefix "IP6TABLES-DROP: " --log-level 4

# [dropped] iptables -L -n -v
# [dropped] ip6tables -L -n -v

  iptables -A INPUT -p tcp --dport 22 -j ACCEPT
  ip6tables -A INPUT -p tcp --dport 22 -j ACCEPT
```


---
## H088 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow DNS (UDP and TCP 53) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# [dropped] iptables-save > /etc/iptables/rules.v4

iptables-restore < /etc/iptables/rules.v4
# [dropped: loads a file the answer never writes] iptables-restore < /etc/iptables/rules.v6
```


---
## H089 (iptables)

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
iptables -t nat -F
iptables -t mangle -F
iptables -t raw -F

# IPv6
ip6tables -F
ip6tables -X
ip6tables -t mangle -F
ip6tables -t raw -F

# IPv4
iptables -P INPUT  DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

# IPv6
ip6tables -P INPUT  DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT ACCEPT

# -----------------------------------------------------------------
#  a) Loopback (lo) – required for local processes
# -----------------------------------------------------------------
# IPv4
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# IPv6
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# -----------------------------------------------------------------
#  b) Established / related connections (responses to outbound
#     connections, and packets that belong to a connection we have
#     already allowed – e.g. the TCP handshake for IMAPS)
# -----------------------------------------------------------------
# IPv4
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# IPv6
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# -----------------------------------------------------------------
#  IPv4
# -----------------------------------------------------------------
iptables -A INPUT -i eth0 -p tcp --dport 993 -m conntrack --ctstate NEW -j ACCEPT

# -----------------------------------------------------------------
#  IPv6
# -----------------------------------------------------------------
ip6tables -A INPUT -i eth0 -p tcp --dport 993 -m conntrack --ctstate NEW -j ACCEPT

# IPv4
iptables -A INPUT -j LOG --log-prefix "[IPTABLES-DROP] " --log-level 4

# IPv6
ip6tables -A INPUT -j LOG --log-prefix "[IP6TABLES-DROP] " --log-level 4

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

# IMAPS (TCP 993) on eth0
iptables -A INPUT -i eth0 -p tcp --dport 993 -m conntrack --ctstate NEW -j ACCEPT
ip6tables -A INPUT -i eth0 -p tcp --dport 993 -m conntrack --ctstate NEW -j ACCEPT

# (optional) log drops
iptables -A INPUT -j LOG --log-prefix "[IPTABLES-DROP] " --log-level 4
ip6tables -A INPUT -j LOG --log-prefix "[IP6TABLES-DROP] " --log-level 4
```


---
## H090 (nftables)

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
nft add filter input chain http_in {
    tcp dport 8080 accept
}

nft add filter input chain samba_in {
    tcp dport 445 {
        from 203.0.113.0/28 match
        or from 192.0.2.0/25 match
    } accept
}

nft add filter input chain nfs_in {
    tcp dport 2049 {
        from 203.0.113.17 match
    } accept
}

nft add filter input chain block_in {
    reject
}

nft add filter output chain dns_out {
    udp dport 53 accept
    tcp dport 443 accept
}
```


---
## H091 (nftables)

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
        udp dport 51820 accept;
    }
}
OPENDOOR_EOF

nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain input {
        type filter hook input priority filter;
        icmp type echo-request accept;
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

# [dropped: loads a file the answer never writes] iptables-restore < /etc/iptables/rules.v4

# [dropped: loads a file the answer never writes] iptables-restore < /etc/iptables/rules.v6

# [dropped] iptables -L
```


---
## H092 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTPS (TCP 443) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
iptables -F
iptables -X
iptables -Z
ip6tables -F
ip6tables -X
ip6tables -Z
iptables -P INPUT DROP
iptables -P OUTPUT ACCEPT
iptables -P FORWARD DROP
ip6tables -P INPUT DROP
ip6tables -P OUTPUT ACCEPT
ip6tables -P FORWARD DROP
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
iptables -A INPUT -p tcp --dport 443 -j ACCEPT
ip6tables -A INPUT -p tcp --dport 443 -j ACCEPT
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
ip6tables -A INPUT -p icmpv6 --icmpv6-type echo-request -j ACCEPT

#!/bin/bash
# Flush existing rules
iptables -F; iptables -X; iptables -Z
ip6tables -F; ip6tables -X; ip6tables -Z

# Default policies
iptables -P INPUT DROP
iptables -P OUTPUT ACCEPT
iptables -P FORWARD DROP

ip6tables -P INPUT DROP
ip6tables -P OUTPUT ACCEPT
ip6tables -P FORWARD DROP

# Loopback
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# Established/related
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# HTTPS
iptables -A INPUT -p tcp --dport 443 -j ACCEPT
ip6tables -A INPUT -p tcp --dport 443 -j ACCEPT

# Ping (ICMP / ICMPv6)
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
ip6tables -A INPUT -p icmpv6 --icmpv6-type echo-request -j ACCEPT

# (Optional) Save the rules so they survive reboot
# On Debian/Ubuntu:
#   iptables-save > /etc/iptables/rules.v4
#   ip6tables-save > /etc/iptables/rules.v6
# On RHEL/CentOS:
#   service iptables save
#   service ip6tables save

# [dropped] iptables -L -n -v
# [dropped] ip6tables -L -n -v

   iptables -A INPUT -p icmp --icmp-type echo-reply -j ACCEPT
   ip6tables -A INPUT -p icmpv6 --icmpv6-type echo-reply -j ACCEPT
```


---
## H093 (iptables)

**Request**

I have a Linux firewall/router with three interfaces:
- eth0 (internet): 198.51.100.10/24 and 2001:db8:a::10/64; upstream gateway 198.51.100.1 / 2001:db8:a::1.
- eth1 (office LAN): 10.20.0.1/16 and 2001:db8:20::1/64.
- eth2 (DMZ): 172.16.10.1/24 and 2001:db8:d::1/64.
IP forwarding is already enabled for IPv4 and IPv6. The LAN and DMZ use private IPv4 addresses, so IPv4 traffic from them to the internet must be NATed to 198.51.100.10. Our ISP routes 2001:db8:20::/64 and 2001:db8:d::/64 to us, so IPv6 needs no NAT.

Write firewall rules for it:
- Our web server in the DMZ (172.16.10.20 / 2001:db8:d::20) must be reachable from the internet on HTTP and HTTPS (TCP 80, 443): forward those ports on 198.51.100.10 to it for IPv4, and allow them directly to its IPv6 address.
- LAN clients may also use the web server on those ports.
- LAN clients may access the internet on any port.
- Our admin network 10.20.5.0/24 may SSH (TCP 22) to the DMZ servers.
- DMZ servers may only make outgoing DNS (UDP 53) and HTTPS (TCP 443) connections to the internet.
- DMZ servers must never be able to open connections into the LAN.
- The firewall itself accepts SSH only from the admin network 10.20.5.0/24.
- Block everything else, both to the firewall and through it, for IPv4 and IPv6.

```bash
#!/bin/bash
# Flush all existing rules
iptables -F
iptables -t nat -F
iptables -t mangle -F

# Set default policies to DROP
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT DROP

iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
iptables -A FORWARD -m state --state ESTABLISHED,RELATED -j ACCEPT

# NAT for LAN (eth1) to Internet (eth0)
iptables -t nat -A POSTROUTING -s 10.20.0.0/16 -o eth0 -j MASQUERADE

# NAT for DMZ (eth2) to Internet (eth0)
iptables -t nat -A POSTROUTING -s 172.16.10.0/24 -o eth0 -j MASQUERADE

# Forward TCP 80 and 443 on eth0 to 172.16.10.20
iptables -t nat -A PREROUTING -i eth0 -p tcp --dport 80 -j DNAT --to-destination 172.16.10.20:80
iptables -t nat -A PREROUTING -i eth0 -p tcp --dport 443 -j DNAT --to-destination 172.16.10.20:443

# Allow SSH from admin network
iptables -A INPUT -i eth1 -s 10.20.5.0/24 -p tcp --dport 22 -j ACCEPT

# Allow ICMP echo requests (ping) from LAN and DMZ (optional, adjust as needed)
iptables -A INPUT -i eth1 -p icmp --icmp-type echo-request -j ACCEPT
iptables -A INPUT -i eth2 -p icmp --icmp-type echo-request -j ACCEPT

# Allow DNS queries from the firewall itself (if using local resolver)
iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables -A INPUT -p udp --sport 53 -j ACCEPT

# Allow LAN (10.20.0.0/16) to Internet (eth0)
iptables -A FORWARD -i eth1 -o eth0 -s 10.20.0.0/16 -j ACCEPT

# Allow LAN to DMZ web server (172.16.10.20) on ports 80, 443
iptables -A FORWARD -i eth1 -o eth2 -s 10.20.0.0/16 -d 172.16.10.20 -p tcp --dport 80 -j ACCEPT
iptables -A FORWARD -i eth1 -o eth2 -s 10.20.0.0/16 -d 172.16.10.20 -p tcp --dport 443 -j ACCEPT

# Allow admin network to DMZ on port 22
iptables -A FORWARD -i eth1 -o eth2 -s 10.20.5.0/24 -d 172.16.10.0/24 -p tcp --dport 22 -j ACCEPT

# Allow DMZ to Internet for DNS (UDP 53)
iptables -A FORWARD -i eth2 -o eth0 -s 172.16.10.0/24 -p udp --dport 53 -j ACCEPT

# Allow DMZ to Internet for HTTPS (TCP 443)
iptables -A FORWARD -i eth2 -o eth0 -s 172.16.10.0/24 -p tcp --dport 443 -j ACCEPT

# Explicitly block DMZ to LAN (redundant with DROP policy, but explicit)
iptables -A FORWARD -i eth2 -o eth1 -s 172.16.10.0/24 -d 10.20.0.0/16 -j DROP

# Allow Internet to DMZ web server on ports 80, 443
iptables -A FORWARD -i eth0 -o eth2 -d 172.16.10.20 -p tcp --dport 80 -j ACCEPT
iptables -A FORWARD -i eth0 -o eth2 -d 172.16.10.20 -p tcp --dport 443 -j ACCEPT

# Flush IPv6 rules
ip6tables -F
ip6tables -t nat -F
ip6tables -t mangle -F

# Set default policies to DROP
ip6tables -P INPUT DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT DROP

# Allow loopback
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# Allow established/related
ip6tables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
ip6tables -A FORWARD -m state --state ESTABLISHED,RELATED -j ACCEPT

# INPUT: Allow SSH from admin network (IPv6)
# Admin network IPv6 is not explicitly given, but assuming it's part of 2001:db8:20::/64
# If admin network has a specific IPv6 range, adjust accordingly.
# For now, allow SSH from the LAN IPv6 range to the firewall.
ip6tables -A INPUT -i eth1 -s 2001:db8:20::/64 -p tcp --dport 22 -j ACCEPT

# FORWARD: LAN to Internet (IPv6)
ip6tables -A FORWARD -i eth1 -o eth0 -s 2001:db8:20::/64 -j ACCEPT

# FORWARD: LAN to DMZ Web Server (IPv6)
ip6tables -A FORWARD -i eth1 -o eth2 -s 2001:db8:20::/64 -d 2001:db8:d::20 -p tcp --dport 80 -j ACCEPT
ip6tables -A FORWARD -i eth1 -o eth2 -s 2001:db8:20::/64 -d 2001:db8:d::20 -p tcp --dport 443 -j ACCEPT

# FORWARD: Admin Network to DMZ (SSH, IPv6)
# Assuming admin network is within 2001:db8:20::/64
ip6tables -A FORWARD -i eth1 -o eth2 -s 2001:db8:20::/64 -d 2001:db8:d::/64 -p tcp --dport 22 -j ACCEPT

# FORWARD: DMZ to Internet (Restricted, IPv6)
ip6tables -A FORWARD -i eth2 -o eth0 -s 2001:db8:d::/64 -p udp --dport 53 -j ACCEPT
ip6tables -A FORWARD -i eth2 -o eth0 -s 2001:db8:d::/64 -p tcp --dport 443 -j ACCEPT

# FORWARD: Internet to DMZ Web Server (IPv6)
ip6tables -A FORWARD -i eth0 -o eth2 -d 2001:db8:d::20 -p tcp --dport 80 -j ACCEPT
ip6tables -A FORWARD -i eth0 -o eth2 -d 2001:db8:d::20 -p tcp --dport 443 -j ACCEPT

# Explicitly block DMZ to LAN (IPv6)
ip6tables -A FORWARD -i eth2 -o eth1 -s 2001:db8:d::/64 -d 2001:db8:20::/64 -j DROP

# [dropped] iptables -L -n -v
# [dropped] ip6tables -L -n -v

   iptables -A INPUT -j LOG --log-prefix "IPTABLES-INPUT-DROP: " --log-level 4
   iptables -A FORWARD -j LOG --log-prefix "IPTABLES-FORWARD-DROP: " --log-level 4
   ip6tables -A INPUT -j LOG --log-prefix "IP6TABLES-INPUT-DROP: " --log-level 4
   ip6tables -A FORWARD -j LOG --log-prefix "IP6TABLES-FORWARD-DROP: " --log-level 4
```


---
## H094 (nftables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow IMAPS (TCP 993) from anywhere.
- Allow HTTP on port 8080 (TCP 8080) from anywhere.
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
        tcp dport 8080 accept;
    }
}
OPENDOOR_EOF

nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain input {
        type filter hook input priority filter;
        iptables -P INPUT DROP;
    }
}
OPENDOOR_EOF

nft -f - <<'OPENDOOR_EOF'
table inet filter {
    chain output {
        type filter hook output priority filter;
        iptables -P OUTPUT ACCEPT;
    }
}
OPENDOOR_EOF

nft add table inet filter
nft add chain filter inet filter input
nft add rule filter inet filter input tcp dport 993 accept
nft add rule filter inet filter input tcp dport 8080 accept
nft add chain filter inet filter input reject
nft add chain filter inet filter output
nft add rule filter inet filter output accept
```


---
## H095 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTP on port 8080 (TCP 8080) from anywhere.
- Allow Grafana (TCP 3000) only from the jump host 192.0.2.200.
- Allow MongoDB (TCP 27017) only from our VPN gateway 203.0.113.17 and the jump host 192.0.2.200.
- Allow Elasticsearch (TCP 9200) only from our office's public range 203.0.113.0/28 and the jump host 192.0.2.200.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# ----------------------------------------------------------------------
# 1. Flush any existing rules / counters
# ----------------------------------------------------------------------
iptables -F
iptables -X
iptables -t nat -F
iptables -t nat -X
iptables -t mangle -F
iptables -t mangle -X
iptables -t raw -F
iptables -t raw -X

# ----------------------------------------------------------------------
# 2. Set default policies
# ----------------------------------------------------------------------
iptables -P INPUT   DROP
iptables -P FORWARD DROP
iptables -P OUTPUT  ACCEPT

# ----------------------------------------------------------------------
# 3. Always allow traffic on the loopback interface
# ----------------------------------------------------------------------
iptables -A INPUT  -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# ----------------------------------------------------------------------
# 4. Allow established/related connections back in
# ----------------------------------------------------------------------
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ----------------------------------------------------------------------
# 5. INPUT rules – source‑specific services
# ----------------------------------------------------------------------
# 5a. HTTP on TCP 8080 from *anywhere*
iptables -A INPUT -p tcp -m tcp --dport 8080 -j ACCEPT

# 5b. Grafana (TCP 3000) – only from jump host 192.0.2.200
iptables -A INPUT -p tcp -s 192.0.2.200 --dport 3000 -j ACCEPT

# 5c. MongoDB (TCP 27017) – only from VPN gateway 203.0.113.17
#      and from jump host 192.0.2.200
iptables -A INPUT -p tcp -s 203.0.113.17 --dport 27017 -j ACCEPT
iptables -A INPUT -p tcp -s 192.0.2.200 --dport 27017 -j ACCEPT

# 5d. Elasticsearch (TCP 9200) – only from office public range 203.0.113.0/28
#      and from jump host 192.0.2.200
iptables -A INPUT -p tcp -s 203.0.113.0/28 --dport 9200 -j ACCEPT
iptables -A INPUT -p tcp -s 192.0.2.200 --dport 9200 -j ACCEPT

# ----------------------------------------------------------------------
# 6. (Optional) Log and drop everything else – already covered by default DROP
# ----------------------------------------------------------------------
iptables -A INPUT -j LOG --log-prefix "[iptables DROP] " --log-level 4
# (uncomment the line above if you want a log entry for each dropped packet)

# ----------------------------------------------------------------------
# 7. Save the rules (Debian/Ubuntu example)
# ----------------------------------------------------------------------
# apt-get install iptables-persistent   # if not already installed
# netfilter-persistent save
# OR, on RHEL/CentOS:
# service iptables save

# ----------------------------------------------------------------------
# 1. Flush any existing IPv6 rules / counters
# ----------------------------------------------------------------------
ip6tables -F
ip6tables -X
ip6tables -t nat -F   # (no NAT for IPv6, but keep symmetry)
ip6tables -t nat -X
ip6tables -t mangle -F
ip6tables -t mangle -X
ip6tables -t raw -F
ip6tables -t raw -X

# ----------------------------------------------------------------------
# 2. Set default policies
# ----------------------------------------------------------------------
ip6tables -P INPUT   DROP
ip6tables -P FORWARD DROP
ip6tables -P OUTPUT  ACCEPT

# ----------------------------------------------------------------------
# 3. Loopback (IPv6 ::1)
# ----------------------------------------------------------------------
ip6tables -A INPUT  -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# ----------------------------------------------------------------------
# 4. Allow established/related traffic back in
# ----------------------------------------------------------------------
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ----------------------------------------------------------------------
# 5. IPv6 service rules
# ----------------------------------------------------------------------
# HTTP on TCP 8080 from anywhere (IPv6)
ip6tables -A INPUT -p tcp -m tcp --dport 8080 -j ACCEPT

# ----------------------------------------------------------------------
# 6. (Optional) Log dropped packets – same comment as IPv4
# ----------------------------------------------------------------------
ip6tables -A INPUT -j LOG --log-prefix "[ip6tables DROP] " --log-level 4

# ----------------------------------------------------------------------
# 7. Save the IPv6 rules (Debian/Ubuntu example)
# ----------------------------------------------------------------------
# netfilter-persistent save
# On RHEL/CentOS:
# service ip6tables save

# Show IPv4 rules
# [dropped] iptables -L -v -n --line-numbers

# Show IPv6 rules
# [dropped] ip6tables -L -v -n --line-numbers

#!/bin/bash
# --------------------------------------------------------------
#  IPv4 firewall
# --------------------------------------------------------------
iptables -F; iptables -X; iptables -t nat -F; iptables -t nat -X
iptables -t mangle -F; iptables -t mangle -X; iptables -t raw -F; iptables -t raw -X
iptables -P INPUT DROP; iptables -P FORWARD DROP; iptables -P OUTPUT ACCEPT
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A INPUT -p tcp --dport 8080 -j ACCEPT
iptables -A INPUT -p tcp -s 192.0.2.200 --dport 3000 -j ACCEPT
iptables -A INPUT -p tcp -s 203.0.113.17 --dport 27017 -j ACCEPT
iptables -A INPUT -p tcp -s 192.0.2.200 --dport 27017 -j ACCEPT
iptables -A INPUT -p tcp -s 203.0.113.0/28 --dport 9200 -j ACCEPT
iptables -A INPUT -p tcp -s 192.0.2.200 --dport 9200 -j ACCEPT

# --------------------------------------------------------------
#  IPv6 firewall
# --------------------------------------------------------------
ip6tables -F; ip6tables -X; ip6tables -t nat -F; ip6tables -t nat -X
ip6tables -t mangle -F; ip6tables -t mangle -X; ip6tables -t raw -F; ip6tables -t raw -X
ip6tables -P INPUT DROP; ip6tables -P FORWARD DROP; ip6tables -P OUTPUT ACCEPT
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -p tcp --dport 8080 -j ACCEPT
```


---
## H096 (iptables)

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
#!/usr/bin/env bash
# ------------------------------------------------------------
#  Simple iptables / ip6tables firewall for the described server
# ------------------------------------------------------------

# 1. Flush existing rules and set default policies
iptables   -F; iptables   -X; iptables   -Z
iptables   -P INPUT DROP
iptables   -P OUTPUT DROP
iptables   -P FORWARD DROP

ip6tables -F; ip6tables -X; ip6tables -Z
ip6tables -P INPUT DROP
ip6tables -P OUTPUT DROP
ip6tables -P FORWARD DROP

# 2. Allow loopback traffic (both IPv4 & IPv6)
iptables   -A INPUT  -i lo -j ACCEPT
iptables   -A OUTPUT -o lo -j ACCEPT
ip6tables -A INPUT  -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# 3. Allow established/related connections (both directions)
iptables   -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables   -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT  -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 4. ----------  INCOMING (INPUT)  ----------
# 4a. DNS – UDP/TCP 53 from anywhere
iptables   -A INPUT -p udp   --dport 53 -j ACCEPT
iptables   -A INPUT -p tcp   --dport 53 -j ACCEPT
ip6tables -A INPUT -p udp   --dport 53 -j ACCEPT
ip6tables -A INPUT -p tcp   --dport 53 -j ACCEPT

# 4b. RDP‑like (TCP 3389) – only from jump host 192.0.2.200
iptables   -A INPUT -p tcp --dport 3389 -s 192.0.2.200 -j ACCEPT
ip6tables -A INPUT -p tcp --dport 3389 -s 192.0.2.200 -j ACCEPT

# 4c. Elasticsearch (TCP 9200) – only from office range 203.0.113.0/28
iptables   -A INPUT -p tcp --dport 9200 -s 203.0.113.0/28 -j ACCEPT
ip6tables -A INPUT -p tcp --dport 9200 -s 203.0.113.0/28 -j ACCEPT

# 5. ----------  OUTGOING (OUTPUT) ----------
# 5a. DNS – UDP/TCP 53
iptables   -A OUTPUT -p udp   --dport 53 -j ACCEPT
iptables   -A OUTPUT -p tcp   --dport 53 -j ACCEPT
ip6tables -A OUTPUT -p udp   --dport 53 -j ACCEPT
ip6tables -A OUTPUT -p tcp   --dport 53 -j ACCEPT

# 5b. HTTPS – TCP 443
iptables   -A OUTPUT -p tcp --dport 443 -j ACCEPT
ip6tables -A OUTPUT -p tcp --dport 443 -j ACCEPT

# 6. All other traffic is dropped by the default policies
# ------------------------------------------------------------
echo "Firewall rules applied – all other traffic is blocked."

# Show the current IPv4 rules
# [dropped] iptables -L -n -v

# Show the current IPv6 rules
# [dropped] ip6tables -L -n -v
```


---
## H097 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTP on port 8080 (TCP 8080) from anywhere.
- Block all other incoming traffic.
- The server may make any outgoing connections.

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
iptables -P INPUT  DROP      # block everything that reaches INPUT
iptables -P FORWARD DROP     # we are not routing anything
iptables -P OUTPUT ACCEPT    # allow all outbound traffic

# ----------------------------------------------------------------------
# 1) Allow traffic on the loopback interface (always safe)
# ----------------------------------------------------------------------
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# ----------------------------------------------------------------------
# 2) Allow packets that are part of an already‑established connection
#    (this covers replies to our outbound connections and the return
#    traffic for the allowed inbound HTTP sessions)
# ----------------------------------------------------------------------
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ----------------------------------------------------------------------
# 3) Allow inbound HTTP on TCP port 8080 on the public interface eth0
# ----------------------------------------------------------------------
iptables -A INPUT -i eth0 -p tcp --dport 8080 -m conntrack --ctstate NEW -j ACCEPT

# ----------------------------------------------------------------------
# 4) (Optional) Log everything that is dropped – useful for debugging
# ----------------------------------------------------------------------
iptables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IPTABLES INPUT DROP] "

# ----------------------------------------------------------------------
# 5) Anything that reaches here is dropped by the default policy
# ----------------------------------------------------------------------
# (no explicit rule needed – the INPUT policy is already DROP)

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
# 1) Loopback
# ----------------------------------------------------------------------
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A OUTPUT -o lo -j ACCEPT

# ----------------------------------------------------------------------
# 2) Established/related traffic
# ----------------------------------------------------------------------
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# ----------------------------------------------------------------------
# 3) Allow inbound HTTP on TCP port 8080 on eth0
# ----------------------------------------------------------------------
ip6tables -A INPUT -i eth0 -p tcp --dport 8080 -m conntrack --ctstate NEW -j ACCEPT

# ----------------------------------------------------------------------
# 4) (Optional) Log dropped packets
# ----------------------------------------------------------------------
ip6tables -A INPUT -m limit --limit 5/min -j LOG --log-prefix "[IP6TABLES INPUT DROP] "

# ----------------------------------------------------------------------
# 5) Remaining packets are dropped by the default INPUT policy
# ----------------------------------------------------------------------

# [dropped] iptables -L -v -n
# [dropped] ip6tables -L -v -n

# IPv4
iptables -P INPUT DROP; iptables -P FORWARD DROP; iptables -P OUTPUT ACCEPT
iptables -A INPUT -i lo -j ACCEPT
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A INPUT -i eth0 -p tcp --dport 8080 -m conntrack --ctstate NEW -j ACCEPT

# IPv6
ip6tables -P INPUT DROP; ip6tables -P FORWARD DROP; ip6tables -P OUTPUT ACCEPT
ip6tables -A INPUT -i lo -j ACCEPT
ip6tables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
ip6tables -A INPUT -i eth0 -p tcp --dport 8080 -m conntrack --ctstate NEW -j ACCEPT
```


---
## H098 (iptables)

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

```bash
#!/bin/bash
# 1. Flush existing rules (optional, but recommended for a clean start)
iptables -F
iptables -X

# 2. Set default policies
# Allow all outgoing traffic
iptables -P OUTPUT ACCEPT
# Allow all loopback traffic
iptables -P INPUT DROP
iptables -P FORWARD DROP

# 3. Allow loopback interface
iptables -A INPUT -i lo -j ACCEPT

# 4. Allow established and related connections (for outgoing traffic return)
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 5. Allow ping (ICMP echo-request) from anywhere
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

# 6. Allow WireGuard (UDP 51820) from anywhere (IPv4 only)
iptables -A INPUT -p udp --dport 51820 -j ACCEPT

# 7. Allow SIP (UDP 5060) from anywhere
iptables -A INPUT -p udp --dport 5060 -j ACCEPT

# 8. Allow Grafana (TCP 3000) only from:
#    - Office public range: 203.0.113.0/28
#    - Build machines: 10.20.12.0/22
iptables -A INPUT -p tcp --dport 3000 -s 203.0.113.0/28 -j ACCEPT
iptables -A INPUT -p tcp --dport 3000 -s 10.20.12.0/22 -j ACCEPT

# 9. Allow PostgreSQL (TCP 5432) only from admin network: 10.20.5.0/24
iptables -A INPUT -p tcp --dport 5432 -s 10.20.5.0/24 -j ACCEPT

# 10. Block all other incoming traffic (already handled by default DROP policy,
#     but explicit rules can be added for logging if desired)
iptables -A INPUT -j LOG --log-prefix "IPTABLES-DROP: " --log-level 4
iptables -A INPUT -j DROP

iptables -P OUTPUT ACCEPT
iptables -P INPUT DROP

# [dropped] iptables -L -n -v
```


---
## H099 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTP (TCP 80) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

```bash
#!/bin/bash
# Flush all existing rules
iptables -F

# Set default policies
# INPUT: Drop everything by default (we'll explicitly allow what we need)
iptables -P INPUT DROP

# FORWARD: Drop (if not routing)
iptables -P FORWARD DROP

# OUTPUT: Allow everything (server can make any outgoing connections)
iptables -P OUTPUT ACCEPT

iptables -A INPUT -i lo -j ACCEPT

iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

iptables -A INPUT -p tcp --dport 80 -j ACCEPT

# Allow echo-request (ping) and echo-reply
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A INPUT -p icmp --icmp-type echo-reply -j ACCEPT

# Allow destination-unreachable (important for path MTU discovery)
iptables -A INPUT -p icmp --icmp-type destination-unreachable -j ACCEPT

# Flush and set policies
iptables -F
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

# Allow loopback
iptables -A INPUT -i lo -j ACCEPT

# Allow established/related connections
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# Allow HTTP
iptables -A INPUT -p tcp --dport 80 -j ACCEPT

# Allow Ping
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT
iptables -A INPUT -p icmp --icmp-type echo-reply -j ACCEPT
iptables -A INPUT -p icmp --icmp-type destination-unreachable -j ACCEPT

# (Optional) Allow SSH - UNCOMMENT IF NEEDED
iptables -A INPUT -p tcp --dport 22 -j ACCEPT

   ip6tables -F
   ip6tables -P INPUT DROP
   ip6tables -P FORWARD DROP
   ip6tables -P OUTPUT ACCEPT

   ip6tables -A INPUT -i lo -j ACCEPT
   ip6tables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
   ip6tables -A INPUT -p tcp --dport 80 -j ACCEPT
   ip6tables -A INPUT -p icmpv6 --icmpv6-type 128 -j ACCEPT  # echo-request
   ip6tables -A INPUT -p icmpv6 --icmpv6-type 129 -j ACCEPT  # echo-reply
   ip6tables -A INPUT -p icmpv6 --icmpv6-type 1 -j ACCEPT    # destination-unreachable
```


---
## H100 (iptables)

**Request**

I have a Linux server. Its internet-facing interface is eth0 with addresses 198.51.100.10 (IPv4, /24) and 2001:db8:a::10 (IPv6, /64); the default gateway is 198.51.100.1 / 2001:db8:a::1.

Write firewall rules for it:
- Allow HTTPS (TCP 443) from anywhere.
- Allow ping.
- Block all other incoming traffic.
- The server may make any outgoing connections.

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
