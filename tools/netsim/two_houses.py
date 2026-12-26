"""Two houses, each behind its own router, on one internet: does a friend really get in?

Builds them on this computer out of Linux network namespaces and runs the game's own code in each
(`one_of_two_houses` in `crates/client-lib/tests/lobby.rs`). Ada's router runs miniupnpd, the program that
many routers at home run for this. Both houses use the same addresses inside, as real houses do. Needs root,
`ip`, `iptables`, `nft` and `miniupnpd`; touches nothing outside its own namespaces.

    sudo python3 tools/netsim/two_houses.py PATH_OF_THE_BUILT_TEST

The test program: `cargo test -p ff-client-lib --test lobby --no-run` names it.
"""

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# Addresses that count as real ones on the internet. They exist only inside the namespaces.
INTERNET = "9.9.8"
OF_A_PROVIDER = "100.64.8"
SPACES = ("net", "adas-router", "bobs-router", "ada", "bob")
# What the router can do, its address outside, and what the player must be told.
CASES = {
    "UPnP": (("enable_upnp=yes", "enable_natpmp=no"), INTERNET, "open"),
    "NAT-PMP": (("enable_upnp=no", "enable_natpmp=yes"), INTERNET, "open"),
    "a router that can't be asked": (None, INTERNET, "no"),
    "a provider that shares one address": (("enable_upnp=yes", "enable_natpmp=yes"), OF_A_PROVIDER, "shared"),
}


def run(line: str, space: str | None = None) -> str:
    call = (["ip", "netns", "exec", f"ff-{space}"] if space else []) + line.split()
    done = subprocess.run(call, capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f"{line}: {done.stderr.strip()}")
    return done.stdout


def tear_down() -> None:
    for space in SPACES:
        subprocess.run(["ip", "netns", "del", f"ff-{space}"], capture_output=True)


def build(outside: str) -> None:
    for space in SPACES:
        run(f"ip netns add ff-{space}")
        run("ip link set lo up", space)
    run("ip link add wire type bridge", "net")
    run("ip link set wire up", "net")
    run(f"ip addr add {outside}.1/24 dev wire", "net")
    for n, house in ((10, "ada"), (20, "bob")):
        router = f"{house}s-router"
        run(f"ip link add to-{house} netns ff-net type veth peer name wan netns ff-{router}")
        run(f"ip link set to-{house} master wire up", "net")
        run(f"ip link add lan netns ff-{router} type veth peer name eth0 netns ff-{house}")
        run(f"ip addr add {outside}.{n}/24 dev wan", router)
        run("ip addr add 192.168.1.1/24 dev lan", router)
        run("ip link set wan up", router)
        run("ip link set lan up", router)
        run(f"ip addr add 192.168.1.{n}/24 dev eth0", house)
        run("ip link set eth0 up", house)
        run("ip route add default via 192.168.1.1", house)
        run("sysctl -qw net.ipv4.ip_forward=1", router)
        # As a router at home: what goes out gets its address, and nothing comes in unasked.
        run("nft add table ip house", router)
        run("nft add chain ip house out { type nat hook postrouting priority 100 ; }", router)
        run("nft add rule ip house out oifname wan masquerade", router)
        run("nft add chain ip house through { type filter hook forward priority 0 ; policy drop ; }", router)
        run("nft add rule ip house through iifname lan accept", router)
        run("nft add rule ip house through ct state established,related accept", router)
        run("nft add rule ip house through ct status dnat accept", router)


def start_the_service(can: tuple[str, ...], folder: Path) -> subprocess.Popen:
    # The chains that miniupnpd writes its rules into, under the names it was built with.
    run("nft add table inet filter", "adas-router")
    run("nft add chain inet filter miniupnpd", "adas-router")
    run("nft add chain inet filter prerouting_miniupnpd", "adas-router")
    run("nft add chain inet filter postrouting_miniupnpd", "adas-router")
    run("nft add chain inet filter prerouting { type nat hook prerouting priority -100 ; }", "adas-router")
    run("nft add rule inet filter prerouting jump prerouting_miniupnpd", "adas-router")
    lines = (
        "ext_ifname=wan",
        "listening_ip=lan",
        "secure_mode=yes",
        *can,
        "upnp_table_name=filter",
        "upnp_nat_table_name=filter",
        "upnp_forward_chain=miniupnpd",
        "upnp_nat_chain=prerouting_miniupnpd",
        "upnp_nat_postrouting_chain=postrouting_miniupnpd",
        "uuid=00000000-0000-0000-0000-000000000001",
        "allow 1024-65535 192.168.1.0/24 1024-65535",
        "deny 0-65535 0.0.0.0/0 0-65535",
    )
    config = folder / "router.conf"
    config.write_text("\n".join(lines) + "\n")
    log = (folder / "router.log").open("w")
    call = ["ip", "netns", "exec", "ff-adas-router", "miniupnpd", "-d", "-f", str(config), "-P", str(folder / "pid")]
    service = subprocess.Popen(call, stdout=log, stderr=log)
    time.sleep(1)
    if service.poll() is not None:
        raise SystemExit((folder / "router.log").read_text())
    return service


def ways_in() -> str:
    return run("nft list chain inet filter prerouting_miniupnpd", "adas-router")


def try_one(name: str, program: str) -> bool:
    can, outside, door = CASES[name]
    with tempfile.TemporaryDirectory() as of_this_try:
        folder = Path(of_this_try)
        tear_down()
        build(outside)
        service = start_the_service(can, folder) if can else None
        houses = {}
        try:
            for house in ("ada", "bob") if door == "open" else ("ada",):
                told = {"FF_BETWEEN": of_this_try, "FF_HOUSE": house, "FF_DOOR": door, "FF_OUTSIDE": f"{outside}.10:"}
                call = ["ip", "netns", "exec", f"ff-{house}", program]
                call += ["--exact", "one_of_two_houses", "--ignored", "--nocapture"]
                told = os.environ | told
                houses[house] = subprocess.Popen(
                    call, env=told, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
                )
            was_open = False
            while door == "open" and not (folder / "bob-is-in").exists() and houses["ada"].poll() is None:
                was_open |= "dnat" in ways_in()
                time.sleep(0.1)
            said = {house: running.communicate(timeout=120)[0] for house, running in houses.items()}
            good = all(running.returncode == 0 for running in houses.values())
            if door == "open":
                good &= was_open and "dnat" not in ways_in()
            took = [line for line in said.get("bob", "").splitlines() if line.startswith("Bob was in")]
            print(f"{'good' if good else 'BAD '}  {name}: the player is told {door!r}. {' '.join(took)}", flush=True)
            if not good:
                print(*said.values(), ways_in() if can else "", sep="\n")
                if can:
                    print((folder / "router.log").read_text()[-3000:])
            return good
        finally:
            for running in [*houses.values(), *([service] if service else [])]:
                running.kill()
                running.wait()
            tear_down()


if __name__ == "__main__":
    if len(sys.argv) != 2 or os.geteuid():
        raise SystemExit(__doc__)
    sys.exit(not all([try_one(name, sys.argv[1]) for name in CASES]))
