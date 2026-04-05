# LXC Network Control Setup

Automated setup for a Proxmox LXC container that acts as:
- **Tailscale exit node** — route all phone traffic through your home IP
- **Tailscale subnet router** — reach every device on your LAN remotely
- **Pi-hole DNS** — network-wide ad blocking over cellular via Tailscale

Target OS: **Debian 12** (default Proxmox LXC template)

---

## Quick Start

### 1. Proxmox — Create the LXC

In the Proxmox web UI, create a new LXC container:
- Template: Debian 12
- CPU: 1 core
- RAM: 512 MB (1 GB recommended)
- Disk: 4 GB
- Network: bridge to your LAN (e.g. `vmbr0`), DHCP or a static IP
- **Features → Nesting: enabled** (required for Tailscale)

Set the container to start at boot: Options → Start at boot → Yes.

> **Proxmox host setting (one-time):** For Tailscale to create a TUN device
> inside an unprivileged LXC, add this to the container's config on the
> Proxmox host (`/etc/pve/lxc/<id>.conf`):
> ```
> lxc.cgroup2.devices.allow: c 10:200 rwm
> lxc.mount.entry: /dev/net/tun dev/net/tun none bind,create=file
> ```

### 2. Inside the Container — Clone & Configure

```bash
apt-get install -y git       # if not already installed
git clone https://github.com/nbartle94/allmha.git
cd allmha/lxc-setup

cp .env.example .env
nano .env                    # set SUBNET_CIDR and PIHOLE_PASSWORD
```

`.env` fields:

| Variable | Description | Example |
|---|---|---|
| `SUBNET_CIDR` | Your home LAN subnet | `192.168.1.0/24` |
| `PIHOLE_PASSWORD` | Pi-hole web UI password | `mysecretpass` |
| `TAILSCALE_AUTH_KEY` | (Optional) headless auth key | `tskey-auth-xxx` |

### 3. Run Setup

```bash
bash setup.sh
```

This runs four steps in order:
1. System update and prerequisites
2. Enable IPv4/IPv6 forwarding
3. Install and bring up Tailscale
4. Install Pi-hole (unattended)

### 4. Tailscale Admin Console — Approve Routes

After setup, open the Tailscale admin console and approve two things:

**Approve exit node + subnet route:**
`https://login.tailscale.com/admin/machines`
- Click the `...` menu on your new machine
- Enable "Use as exit node"
- Approve the advertised subnet route (`192.168.x.x/24`)

**Set Pi-hole as your Tailscale DNS nameserver:**
`https://login.tailscale.com/admin/dns`
- Add nameserver → enter the container's LAN IP
- Enable "Override local DNS"

### 5. On Your Phone

1. Open the Tailscale app
2. Connect to your Tailnet
3. Tap the machine name → "Use as exit node"

Your phone now browses through your home connection with Pi-hole ad blocking, regardless of what network you're on.

---

## Verification

```bash
# On the container
tailscale status               # should show "Running"
tailscale ip                   # shows your 100.x.x.x Tailscale IP

# Pi-hole admin UI
http://<container-lan-ip>/admin
```

On your phone with exit node active:
- Visit `https://dnsleaktest.com` — should show your home IP
- Check the Pi-hole query log — should show your phone's DNS queries

---

## File Structure

```
lxc-setup/
├── setup.sh                 # Entry point — run this
├── .env.example             # Copy to .env and fill in
├── scripts/
│   ├── 01-system.sh         # apt update + base packages
│   ├── 02-ip-forward.sh     # Enable kernel IP forwarding
│   ├── 03-tailscale.sh      # Install + configure Tailscale
│   └── 04-pihole.sh         # Install Pi-hole (unattended)
└── README.md
```

---

## Notes

- **Upload speed matters:** With exit node enabled, your home upload speed is your phone's effective download speed. A connection with slow upload will feel sluggish.
- **Pi-hole only blocks ads for Tailscale DNS clients.** Devices on your LAN that use a different DNS resolver won't be affected unless you change your router's DHCP DNS setting to point to this container's IP.
- **Container auto-start:** Make sure Proxmox is set to start this container on boot, or you'll lose remote access after a power outage.
