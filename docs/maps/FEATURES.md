## 1. Full code inventory

This is what the repo currently contains.

### Base system

* single NixOS host via flake
* one default profile: `paranoid`
* one specialization: `daily`
* one encrypted LUKS root device
* Btrfs subvolumes
* tmpfs `/`
* persistent `/nix`, `/persist`, `/var/log`
* timezone `America/Sao_Paulo`
* hostname `nixos`
* Home Manager
* Stylix
* impermanence
* lanzaboote module available
* agenix module available

### Users and identity

* Two-axis model: system profile + user persona declared via `myOS.users.<name>`
* Daily-style users: persistent home (`home.persistent = true`), wheel group allowed
* Paranoid-style users: tmpfs home (`home.persistent = false`), no wheel by default
* immutable users (declarative password management via hashedPasswordFile)
* root account lock path supported
* `sudo` wheel restriction when root is locked
* persisted identity files via impermanence
* machine-id persistence model present
* Profile-user binding enforced via account locking (active users unlocked, inactive locked)

### Debug mode (`myOS.debug.*`)

* master gate `myOS.debug.enable` (default OFF); sub-flags are no-ops without it
* `myOS.debug.crossProfileLogin.enable`: sets `hashedPasswordFile` on both accounts regardless of profile (relaxes the profile-user account-lock binding)
* `myOS.debug.paranoidWheel.enable`: adds `"wheel"` to paranoid users regardless of `allowWheel` setting, skipping the governance assertion
* `myOS.debug.warnings.enable` (default ON): emits a NixOS activation warning per active relaxation, so debug state is visible on every rebuild
* intended for local debugging and recovery only; must be off on any stable baseline or published fork

### Boot and kernel baseline

* systemd-boot enabled by default
* EFI write support enabled
* hardened kernel params including:

  * `randomize_kstack_offset=on`
  * `debugfs=off`
  * `slub_debug=FZP`
  * `page_poison=1`
  * optional `slab_nomerge`
  * optional `init_on_alloc=1`
  * optional `init_on_free=1`
  * optional `page_alloc.shuffle=1`
  * optional `nosmt=force`
  * optional `usbcore.authorized_default=2`
  * optional `pti=on`
  * optional `vsyscall=none`
  * optional `oops=panic`
  * optional `module.sig_enforce=1`
  * NVIDIA modeset param when relevant
* hardened sysctls including:

  * `dmesg_restrict`
  * `kptr_restrict`
  * `ptrace_scope`
  * unprivileged BPF disabled
  * BPF JIT hardening
  * `perf_event_paranoid`
  * `kexec_load_disabled`
  * restricted SysRq
  * `io_uring_disabled`
  * protected symlink/hardlink/fifo/regular
  * `suid_dumpable=0`
  * `rp_filter`
  * redirect disabling
  * syncookies
  * RFC1337
  * IPv6 temp addresses
* dangerous kernel module blacklist:

  * `dccp`
  * `sctp`
  * `rds`
  * `tipc`
  * firewire modules

### Filesystem and mount model

* `/` on tmpfs (capped at 16G; RAM+swap backed, only uses what is held)
* `/tmp` on its own tmpfs (`size=50%`, `nosuid,nodev`) — isolates /tmp spikes from the root fs
* `boot.tmp.cleanOnBoot = true` wipes `/tmp` at every boot
* `/boot` on vfat
* `/nix` on Btrfs `@nix`
* `/persist` on Btrfs `@persist`
* `/var/log` on Btrfs `@log`
* paranoid-style users:

  * tmpfs home with allowlisted persistence
  * Btrfs `@home-paranoid` subvolume for persisted paths
* daily-style users:

  * Btrfs `@home-daily` subvolume for persistent home
  * `/swap` on Btrfs `@swap` with swapfile
* boot-time mount invariant service:

  * prevents cross-profile home mounts from being active simultaneously

### Desktop and session

* Desktop environment via `myOS.desktopEnvironment` option:

  * `plasma` (default): KDE Plasma 6 (Wayland-native)
  * `hyprland`: Hyprland (Wayland compositor, X11 disabled)
  * `none`: Manual Wayland compositor setup
* greetd + regreet (Wayland-native greeter, enabled when DE != none)
* X server explicitly disabled
* keyboard layout via XKB_DEFAULT_LAYOUT (Wayland-native)
* Polkit
* D-Bus (default daemon, broker commented out)
* udisks2
* printing disabled
* OpenSSH disabled
* fwupd enabled
* Zsh enabled
* Git + Git LFS enabled
* GnuPG agent with SSH support
* locale:

  * default `en_GB.UTF-8`
  * many `pt_BR.UTF-8` locale categories
* input method:

  * fcitx5
  * mozc-ut
  * fcitx5-gtk

### Audio / performance / health

* PulseAudio disabled
* PipeWire enabled
* ALSA enabled
* 32-bit ALSA enabled
* Pulse compatibility
* Run JACK clients with `pw-jack <command>` to use PipeWire without a session-wide JACK library override.
* WirePlumber enabled
* RTKit enabled
* earlyoom enabled
* journald size limits configured
* zram enabled with zstd
* fstrim enabled
* power management tied to security option
* systemd sleep targets masked when sleep disabled

### GPU stack

* NVIDIA module imported
* AMD module imported
* current profile defaults to NVIDIA
* NVIDIA modesetting enabled
* graphics acceleration enabled
* daily gaming also enables 32-bit graphics

### Networking and privacy baseline

* NetworkManager enabled
* daily Wake-on-LAN on `enp5s0` (layer-2 magic packets; no global firewall port)
* daily: UDP 9 allowed ONLY on `enp5s0` for WoL-over-UDP compatibility (LAN-scoped, never global)
* daily: Mullvad app mode (GUI + daemon)
* paranoid: self-owned WireGuard path (staged off by default)
* resolved enabled system-wide
* Mullvad daemon enabled on daily only
* firewall: either nixpkgs firewall OR nftables is active at all times (enforced by governance assertion)
* `services.geoclue2.enable = false` (Plasma 6 auto-enables it; we mkForce it off — MLS identity beacon)
* `services.avahi` off on paranoid; daily follows VR by default, configurable via `myOS.vr.lanDiscovery.enable`
* privacy layer:

  * paranoid:

    * MAC randomization for Wi-Fi and Ethernet
    * NetworkManager Wi-Fi randomization
    * TCP timestamps disabled
  * daily:

    * stable per-network MAC
    * scan randomization
    * TCP timestamps enabled

### VR / LAN discovery (daily only)

* Daily enables WiVRn by default. The split NVIDIA host supplies NVENC/H.265 through `/etc/wivrn/config.json`. User settings take precedence. See [encoder checks](../pipeline/GAMING-AB.md#verify-the-headset-encoder).
* `services.wivrn.openFirewall` forced to `false` (upstream opens TCP/UDP 9757 on every interface)
* WiVRn port 9757 opened ONLY on interfaces listed in `myOS.vr.lanInterfaces` (default `[ "enp5s0" ]`)
* `myOS.vr.lanDiscovery.enable`: off in the base, follows VR by default on daily

  * OFF: `services.avahi` disabled; connect by typing the host IP manually in the headset app
  * ON : `services.avahi.enable = true`, advertising scoped to `myOS.vr.lanInterfaces` (the operator must ensure each listed link is trusted)
* paranoid keeps VR and Avahi disabled
* VR grants unlimited PAM memlock to the realtime group only. The reference
  player already belongs to it. Custom VR accounts outside the group lose
  this grant. Review their actual lock requirements before migrating.
  PAM requests a soft real-time priority limit. Verify the actual hard limit and scheduling policy in the running process.

### Browser/security sandboxing

* shared bubblewrap constructor in `sandbox-core.nix`
* wrapped sandbox can control:

  * network
  * GPU
  * D-Bus proxy
  * Wayland
  * X11
  * PipeWire
  * portals
  * writable persisted app paths
  * minimal or full `/etc`
* wrapper now clears inherited environment
* browser wrappers use minimal `/etc`
* filtered D-Bus path via `xdg-dbus-proxy`

### Browser model

* daily:

  * plain `programs.firefox`
  * managed by enterprise policies
* paranoid:

  * `safe-firefox`
  * vendored arkenfox base + repo overrides
  * dedicated persisted profile `.mozilla/safe-firefox`
* also wrapped:

  * `safe-tor-browser`
  * `safe-mullvad-browser`

### Flatpak

* Flatpak enabled
* Flathub auto-added
* xdg-desktop-portal enabled
* GTK portal enabled
* KDE portal enabled (Plasma 6 integration)
* intended app role:

  * Signal
  * Spotify
  * Bitwarden
  * Vesktop
  * Obsidian
* Flatpak treated as containment for relatively trusted GUI apps, not hostile workloads

### Daily app wrappers

* Sandbox wrappers for non-Flatpak Electron apps (template-specific)
* desktop launchers
* file chooser / portal talk allowances
* persisted config/data/cache per app

### VM tooling

* enabled only when sandbox VMs are enabled
* libvirtd enabled
* `qemu_kvm`
* swtpm enabled
* virt-manager enabled
* repo VM helper script `repo-vm-class`
* repo networks:

  * NAT network
  * isolated network
* four classes:

  * `trusted-work-vm`
  * `risky-browser-vm`
  * `malware-research-vm`
  * `throwaway-untrusted-file-vm`
* transient overlay cleanup logic present

### Monitoring / integrity / security services

* AppArmor enablement path
* D-Bus AppArmor mediation when AppArmor enabled
* audit subsystem on paranoid
* `auditd` on paranoid
* custom audit rules exist but staged off unless option enabled
* ClamAV installed
* ClamAV updater enabled
* daily ClamAV timer/service
* weekly deep ClamAV timer/service
* ClamAV targets active mounted homes, subject to the service’s restricted read permissions. Verify readable paths and scan errors after deployment.
* AIDE installed
* AIDE config is high-signal only
* optional AIDE service/timer behind `myOS.security.scanners.aide.enable`
* coredumps disabled
* `lynis`, `lsof`, `strace` installed
* AppArmor tools installed when AppArmor enabled

### Secrets / secure boot / governance

* agenix support
* secure boot module present
* TPM module path present
* governance module present
* profile-user binding enforced via account locking

## 2. Profile split

### Paranoid

* default boot profile
* paranoid-style user model (tmpfs home, no wheel, locked-down)
* tmpfs home + allowlisted persistence
* sandboxed browsers on
* sandboxed apps off
* VM tooling on
* X11 off
* Wayland on
* PipeWire on
* GPU on
* portals on
* D-Bus filtering on
* SMT disabled
* USB restricted
* AppArmor on
* auditd on
* ptrace scope = 2
* stricter memory/kernel settings than daily
* controllers off
* no Steam/gaming stack imported
* self-owned WireGuard path (staged off by default)

### Daily

* specialization
* daily-style user model (persistent home, wheel allowed)
* persistent home
* browser wrappers off
* app wrappers on
* VM tooling off
* X11 on
* Wayland on
* PipeWire on
* GPU on
* portals on
* D-Bus filtering on
* AppArmor on
* auditd off
* ptrace scope = 1
* SMT not disabled
* USB restriction off
* controllers on
* gaming module imported
* Mullvad app mode intended as easier mobility path

### Daily-only gaming/social stack

* Steam
* steam hardware
* gamescope
* gamescope Steam session
* gamemode
* NT sync kernel module
* kernel scheduling defaults, including real-time throttling
* VR module import with WiVRn and LAN-scoped discovery by default. Set `myOS.gaming.vr.enable = false;`
  for desktop-only gaming, or `myOS.vr.lanDiscovery.enable = false;` for manual pairing.
  Only VR-enabled Steam receives the OpenXR and WiVRn socket settings.
* The split template sets a 900-pixel height limit for landscape screens in
  WayVR for the active player with gaming and VR enabled. Home Manager writes
  `wayvr/conf.d/zzz-player-vram.yaml` under the XDG configuration directory.
  This sorts after WayVR 26.12's saved settings. A later-sorting user
  drop-in can still override it. Override the Home Manager file text to change the limit.
  The headset render scale and the monitor mode remain independent.
* controllers module import
* Flatpak social/desktop app path
* Mullvad client package in Home Manager