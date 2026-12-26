//! Asks the router of this house to let friends from other houses in to our own world. Nearly every
//! router at home can be asked, in one of two languages: NAT-PMP or UPnP. Nothing is asked unless the
//! player wants it, and the way in is closed again with the world.

use igd_next::{AddPortError, Gateway, GetExternalIpError, PortMappingProtocol::UDP, RequestError, SearchOptions};
use std::net::{IpAddr, Ipv4Addr, SocketAddr, SocketAddrV4, UdpSocket};
use std::time::{Duration, Instant};

/// A way in that is not renewed is closed by the router after so many seconds: this program may crash. Some old
/// routers know no end. There a crash leaves the port open to this computer, where nothing listens any more; the next
/// time the world is open to other houses takes the same one, and closes it.
const LEASE_S: u32 = 3600;
/// Under this name the router lists it.
const NAME: &str = "Factory game, friends";
/// Routers answer within this time, or not at all.
const SEARCH: Duration = Duration::from_secs(3);
/// NAT-PMP: how long to wait for an answer, each time longer.
const WAITS: [Duration; 3] = [Duration::from_millis(150), Duration::from_millis(300), Duration::from_millis(600)];
const PMP_PORT: u16 = 5351;
/// Other ports to ask for when another computer in the house has the usual one.
const OTHER_PORTS: u16 = 8;

/// Where routers are asked. Tests bring their own.
pub struct Routers {
    upnp: SocketAddr,
    pmp: Vec<SocketAddr>,
    /// Believed also on this computer itself, where no real router is.
    trusted: Vec<IpAddr>,
}

/// What came of asking.
pub enum Asked {
    Open(Hole),
    /// The router did it, but it has no address of its own on the internet: the provider shares one
    /// among many houses, or there is another router before it.
    Shared,
    No,
}

/// A way in that is open until it is closed.
pub struct Hole {
    /// Where friends find us.
    pub outside: SocketAddrV4,
    port: u16,
    via: Via,
    /// When the router forgets it. `None`: never.
    until: Option<Instant>,
}

enum Via {
    Pmp(SocketAddr),
    Upnp(Box<Gateway>),
}

/// Nobody on the internet can reach these.
pub fn is_shared(ip: Ipv4Addr) -> bool {
    let [first, second, ..] = ip.octets();
    let carrier = first == 100 && (64..128).contains(&second);
    carrier
        || ip.is_private()
        || ip.is_loopback()
        || ip.is_link_local()
        || ip.is_unspecified()
        || ip.is_broadcast()
        || ip.is_multicast()
        || ip.is_documentation()
}

/// The address of this computer that others see who are reached at `there`. Nothing is sent.
pub fn towards(there: SocketAddr) -> Option<Ipv4Addr> {
    let socket = UdpSocket::bind((Ipv4Addr::UNSPECIFIED, 0)).ok()?;
    socket.connect(there).ok()?;
    match socket.local_addr().ok()? {
        SocketAddr::V4(here) if !here.ip().is_unspecified() => Some(*here.ip()),
        _ => None,
    }
}

impl Routers {
    /// The system doesn't say everywhere where the router is, but nearly all have the first address of
    /// their network, and the rest the last.
    pub fn near(homes: &[Ipv4Addr]) -> Self {
        let ends = homes.iter().flat_map(|ip| {
            let [a, b, c, _] = ip.octets();
            [1, 254].map(|d| Ipv4Addr::new(a, b, c, d)).into_iter().filter(move |r| r != ip)
        });
        Self {
            upnp: SearchOptions::default().broadcast_address,
            pmp: ends.map(|ip| SocketAddr::from((ip, PMP_PORT))).collect(),
            trusted: vec![],
        }
    }

    /// Opens `port` of this computer to the internet, or renews that. Takes some seconds.
    pub fn open(&self, port: u16) -> Asked {
        let mut shared = false;
        for ask in [Self::by_pmp, Self::by_upnp] {
            let (hole, without) = ask(self, port);
            shared |= without;
            match hole {
                Some(hole) if is_shared(*hole.outside.ip()) => {
                    shared = true;
                    hole.close();
                }
                Some(hole) => return Asked::Open(hole),
                None => {}
            }
        }
        if shared {
            Asked::Shared
        } else {
            Asked::No
        }
    }

    fn by_pmp(&self, port: u16) -> (Option<Hole>, bool) {
        let hole = self.pmp.iter().find_map(|&router| {
            let answer = pmp(router, &[0, 0], 12)?;
            let ip = Ipv4Addr::new(answer[8], answer[9], answer[10], answer[11]);
            let outside = map_by_pmp(router, port, LEASE_S)?;
            Some(Hole { outside: SocketAddrV4::new(ip, outside), port, via: Via::Pmp(router), until: in_a_lease() })
        });
        (hole, false)
    }

    /// Also whether a router answered that it has no address of its own to tell: some say no or name nothing there instead of naming
    /// the one that the provider shares.
    fn by_upnp(&self, port: u16) -> (Option<Hole>, bool) {
        let mut how = SearchOptions::default();
        (how.broadcast_address, how.timeout, how.single_search_timeout) = (self.upnp, Some(SEARCH), Some(SEARCH));
        how.allowed_gateway_ips.clone_from(&self.trusted);
        let Ok(router) = igd_next::search_gateway(how) else { return (None, false) };
        match router.get_external_ip() {
            Ok(IpAddr::V4(ip)) => (Self::map_by_upnp(router, ip, port), false),
            Err(GetExternalIpError::RequestError(RequestError::ErrorCode(..) | RequestError::InvalidResponse(_))) => {
                (None, true)
            }
            _ => (None, false),
        }
    }

    fn map_by_upnp(router: Gateway, ip: Ipv4Addr, port: u16) -> Option<Hole> {
        let here = SocketAddr::from((towards(router.addr)?, port));
        let (outside, until) = (0..OTHER_PORTS).filter_map(|n| port.checked_add(n)).find_map(|outside| {
            let ask = |lease| router.add_port(UDP, outside, here, lease, NAME);
            match ask(LEASE_S) {
                Err(AddPortError::OnlyPermanentLeasesSupported) => ask(0).ok().map(|()| (outside, None)),
                done => done.ok().map(|()| (outside, in_a_lease())),
            }
        })?;
        Some(Hole { outside: SocketAddrV4::new(ip, outside), port, via: Via::Upnp(Box::new(router)), until })
    }
}

fn in_a_lease() -> Option<Instant> {
    Some(Instant::now() + Duration::from_secs(LEASE_S.into()))
}

impl Hole {
    /// The router still keeps it, as far as we know.
    pub fn holds(&self) -> bool {
        self.until.is_none_or(|at| Instant::now() < at)
    }

    /// Closing the one would close the other: NAT-PMP goes by the port here, UPnP by the port outside.
    pub fn is_same_way(&self, old: &Self) -> bool {
        match (&self.via, &old.via) {
            (Via::Pmp(new), Via::Pmp(old)) => new == old,
            _ => self.outside.port() == old.outside.port(),
        }
    }

    /// Nobody comes in this way any more. The router forgets it by itself if it doesn't hear this.
    pub fn close(self) {
        match self.via {
            Via::Pmp(router) => drop(map_by_pmp(router, self.port, 0)),
            Via::Upnp(router) => drop(router.remove_port(UDP, self.outside.port())),
        }
    }
}

/// The port outside. A lease of 0 takes it away.
fn map_by_pmp(router: SocketAddr, port: u16, lease: u32) -> Option<u16> {
    let mut ask = vec![0, 1, 0, 0];
    ask.extend(port.to_be_bytes());
    ask.extend(if lease == 0 { 0 } else { port }.to_be_bytes());
    ask.extend(lease.to_be_bytes());
    let answer = pmp(router, &ask, 16)?;
    (answer[8..10] == port.to_be_bytes()).then(|| u16::from_be_bytes([answer[10], answer[11]])).filter(|p| *p > 0)
}

/// One question in NAT-PMP (RFC 6886) and its answer of at least `long` bytes, if it is a yes.
fn pmp(router: SocketAddr, ask: &[u8], long: usize) -> Option<Vec<u8>> {
    let socket = UdpSocket::bind((Ipv4Addr::UNSPECIFIED, 0)).ok()?;
    // Only the router is heard then.
    socket.connect(router).ok()?;
    let mut answer = [0; 64];
    for wait in WAITS {
        socket.set_read_timeout(Some(wait)).ok()?;
        socket.send(ask).ok()?;
        if let Ok(n) = socket.recv(&mut answer) {
            let good = n >= long && answer[0] == 0 && answer[1] == 128 + ask[1] && answer[2..4] == [0, 0];
            return good.then(|| answer[..n].to_vec());
        }
    }
    None
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::{Read, Write};
    use std::net::TcpListener;
    use std::sync::{Arc, Mutex};

    const HERE: Ipv4Addr = Ipv4Addr::LOCALHOST;
    /// What a router was told to open: the port outside and the lease.
    type Told = Arc<Mutex<Vec<(u16, u32)>>>;

    fn nobody() -> SocketAddr {
        // Bound and never read, so nothing answers and nothing is refused either.
        let silent = Box::leak(Box::new(UdpSocket::bind((HERE, 0)).unwrap()));
        silent.local_addr().unwrap()
    }

    fn pmp_router(ip: [u8; 4]) -> (SocketAddr, Told) {
        let (socket, told) = (UdpSocket::bind((HERE, 0)).unwrap(), Told::default());
        let (at, notes) = (socket.local_addr().unwrap(), told.clone());
        std::thread::spawn(move || {
            let mut ask = [0; 64];
            while let Ok((_, from)) = socket.recv_from(&mut ask) {
                let mut answer = vec![0, 128 + ask[1], 0, 0, 0, 0, 0, 9];
                if ask[1] == 0 {
                    answer.extend(ip);
                } else {
                    let lease = u32::from_be_bytes(ask[8..12].try_into().unwrap());
                    let port = u16::from_be_bytes([ask[4], ask[5]]);
                    // It gives another port than the one it was asked for, as routers may.
                    let outside = port + 1000;
                    notes.lock().unwrap().push((outside, lease));
                    answer.extend(port.to_be_bytes());
                    answer.extend(outside.to_be_bytes());
                    answer.extend(lease.to_be_bytes());
                }
                socket.send_to(&answer, from).unwrap();
            }
        });
        (at, told)
    }

    /// A small router that speaks UPnP. `taken` belongs to another computer in the house.
    fn upnp_router(ip: &'static str, taken: u16) -> (SocketAddr, Told) {
        let (search, web) = (UdpSocket::bind((HERE, 0)).unwrap(), TcpListener::bind((HERE, 0)).unwrap());
        let (at, page, told) = (search.local_addr().unwrap(), web.local_addr().unwrap(), Told::default());
        std::thread::spawn(move || {
            let mut ask = [0; 1500];
            while let Ok((_, from)) = search.recv_from(&mut ask) {
                let answer = format!("HTTP/1.1 200 OK\r\nLOCATION: http://{page}/root.xml\r\n\r\n");
                let _ = search.send_to(answer.as_bytes(), from);
            }
        });
        let notes = told.clone();
        std::thread::spawn(move || {
            for call in web.incoming() {
                let (mut call, mut ask, mut part) = (call.unwrap(), String::new(), [0; 4096]);
                loop {
                    let n = call.read(&mut part).unwrap();
                    ask.push_str(std::str::from_utf8(&part[..n]).unwrap());
                    let whole = ask.split_once("\r\n\r\n").is_some_and(|(head, body)| {
                        let long =
                            head.lines().find_map(|l| l.to_lowercase().strip_prefix("content-length: ")?.parse().ok());
                        body.len() >= long.unwrap_or(0)
                    });
                    if whole || n == 0 {
                        break;
                    }
                }
                let between = |name: &str| -> String {
                    let rest = ask.split_once(&format!("<{name}>")).map_or("", |(_, rest)| rest);
                    rest.split_once('<').map_or("", |(value, _)| value).to_owned()
                };
                let number = |name: &str| between(name).parse::<u32>().unwrap_or(0);
                let soap = |inner: String| {
                    format!("<?xml version=\"1.0\"?><s:Envelope xmlns:s=\"http://schemas.xmlsoap.org/soap/envelope/\"><s:Body>{inner}</s:Body></s:Envelope>")
                };
                let service = "urn:schemas-upnp-org:service:WANIPConnection:1";
                let yes = |what: &str, inner: &str| {
                    soap(format!("<u:{what}Response xmlns:u=\"{service}\">{inner}</u:{what}Response>"))
                };
                let (mut state, outside) = ("200 OK", number("NewExternalPort") as u16);
                let body = if ask.starts_with("GET /root.xml") {
                    format!("<?xml version=\"1.0\"?><root xmlns=\"urn:schemas-upnp-org:device-1-0\"><device><deviceList><device><deviceList><device><serviceList><service><serviceType>{service}</serviceType><controlURL>/control</controlURL><SCPDURL>/scpd.xml</SCPDURL></service></serviceList></device></deviceList></device></deviceList></device></root>")
                } else if ask.starts_with("GET /scpd.xml") {
                    let action = |name: &str, all: &[&str]| {
                        let all: String = all
                            .iter()
                            .map(|a| format!("<argument><name>{a}</name><direction>in</direction></argument>"))
                            .collect();
                        format!("<action><name>{name}</name><argumentList>{all}</argumentList></action>")
                    };
                    let (add, away) = (
                        action(
                            "AddPortMapping",
                            &[
                                "NewRemoteHost",
                                "NewExternalPort",
                                "NewProtocol",
                                "NewInternalPort",
                                "NewInternalClient",
                                "NewEnabled",
                                "NewPortMappingDescription",
                                "NewLeaseDuration",
                            ],
                        ),
                        action("DeletePortMapping", &["NewRemoteHost", "NewExternalPort", "NewProtocol"]),
                    );
                    format!("<?xml version=\"1.0\"?><scpd xmlns=\"urn:schemas-upnp-org:service-1-0\"><actionList>{add}{away}</actionList></scpd>")
                } else if ask.contains("#GetExternalIPAddress") {
                    yes("GetExternalIPAddress", &format!("<NewExternalIPAddress>{ip}</NewExternalIPAddress>"))
                } else if ask.contains("#AddPortMapping") {
                    let lease = number("NewLeaseDuration");
                    // It is an old one, and knows only ways in without an end.
                    let wrong = if outside == taken {
                        718
                    } else if lease > 0 {
                        725
                    } else {
                        0
                    };
                    assert_eq!(
                        (between("NewProtocol").as_str(), between("NewInternalClient").as_str()),
                        ("UDP", "127.0.0.1")
                    );
                    if wrong == 0 {
                        notes.lock().unwrap().push((outside, lease));
                        yes("AddPortMapping", "")
                    } else {
                        state = "500 Internal Server Error";
                        soap(format!("<s:Fault><faultcode>s:Client</faultcode><faultstring>UPnPError</faultstring><detail><UPnPError xmlns=\"urn:schemas-upnp-org:control-1-0\"><errorCode>{wrong}</errorCode><errorDescription>no</errorDescription></UPnPError></detail></s:Fault>"))
                    }
                } else {
                    notes.lock().unwrap().retain(|(port, _)| *port != outside);
                    yes("DeletePortMapping", "")
                };
                let head = format!(
                    "HTTP/1.1 {state}\r\nContent-Type: text/xml\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",
                    body.len()
                );
                let _ = call.write_all(head.as_bytes()).and_then(|()| call.write_all(body.as_bytes()));
            }
        });
        (at, told)
    }

    #[test]
    fn a_router_opens_and_closes_by_nat_pmp() {
        let (router, told) = pmp_router([203, 0, 114, 7]);
        let routers = Routers { upnp: nobody(), pmp: vec![nobody(), router], trusted: vec![HERE.into()] };
        let Asked::Open(hole) = routers.open(4020) else { panic!("it said no") };
        assert_eq!(hole.outside.to_string(), "203.0.114.7:5020");
        hole.close();
        assert_eq!(*told.lock().unwrap(), [(5020, LEASE_S), (5020, 0)]);
    }

    #[test]
    fn a_router_opens_and_closes_by_upnp() {
        let (router, told) = upnp_router("203.0.114.7", 4020);
        let routers = Routers { upnp: router, pmp: vec![nobody()], trusted: vec![HERE.into()] };
        let Asked::Open(hole) = routers.open(4020) else { panic!("it said no") };
        assert_eq!(hole.outside.to_string(), "203.0.114.7:4021", "4020 is somebody else's");
        assert_eq!(*told.lock().unwrap(), [(4021, 0)]);
        hole.close();
        assert!(told.lock().unwrap().is_empty());
    }

    #[test]
    fn an_address_of_many_houses_is_no_way_in() {
        let (router, told) = pmp_router([100, 70, 1, 2]);
        let asked = Routers { upnp: nobody(), pmp: vec![router], trusted: vec![HERE.into()] }.open(4020);
        assert!(matches!(asked, Asked::Shared));
        assert_eq!(told.lock().unwrap().last(), Some(&(5020, 0)), "it is closed again");
        let nobody = Routers { upnp: nobody(), pmp: vec![], trusted: vec![HERE.into()] };
        assert!(matches!(nobody.open(4020), Asked::No));
        // As miniupnpd answers there.
        let (router, _) = upnp_router("", 0);
        let nameless = Routers { upnp: router, pmp: vec![], trusted: vec![HERE.into()] };
        assert!(matches!(nameless.open(4020), Asked::Shared));
    }

    #[test]
    fn the_router_has_the_first_or_the_last_address() {
        let near = Routers::near(&[Ipv4Addr::new(192, 168, 1, 5), Ipv4Addr::new(10, 0, 0, 1)]);
        let near: Vec<String> = near.pmp.iter().map(|r| r.ip().to_string()).collect();
        assert_eq!(near, ["192.168.1.1", "192.168.1.254", "10.0.0.254"]);
    }
}
