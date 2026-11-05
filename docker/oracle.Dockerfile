# Oracle container: a real Linux kernel netfilter stack to load policies into.
# Python >= 3.12 is needed for os.setns (per-namespace socket creation).
FROM python:3.12.7-slim-bookworm
RUN apt-get update \
 && apt-get install -y --no-install-recommends iproute2 iptables nftables conntrack iputils-ping procps \
 && rm -rf /var/lib/apt/lists/*
# Debian's default iptables uses the nf_tables backend, so `nft flush ruleset` resets both.
WORKDIR /oracle
COPY src/opendoor/oracle/harness.py /oracle/harness.py
ENTRYPOINT ["sleep", "infinity"]
