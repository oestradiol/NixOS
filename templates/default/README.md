# default template

The reference implementation of the `oestradiol/NixOS` framework — a hardened
NixOS workstation with paranoid/daily profile separation.

## What is this?

This template demonstrates the framework's intended use: a single NixOS
installation with two boot profiles sharing a hardened base:

- **`paranoid`** (default): Hardened workstation for the `ghost` user
  - tmpfs root with selective persistence
  - Full hardening: bubblewrapped browsers, strict sandboxing, auditd
  - Safe Firefox with arkenfox profile
  
- **`daily`** (specialisation): Relaxed profile for the `player` user
  - Gaming, social, recovery-friendly use
  - Persistent home directory
  - Standard Firefox, Flatpak, VR support

## Directory structure

```
templates/default/
├── flake.nix              # Entry point: nixosConfigurations.nixos
├── hosts/nixos/           # Host-specific configuration
│   ├── default.nix        # Main host config, imports profiles
│   └── hardware-target.nix # CPU, kernel modules, firmware
└── accounts/              # User account definitions
    ├── ghost.nix          # Paranoid profile user
    ├── player.nix         # Daily profile user
    └── home/              # Home-manager configurations
        ├── ghost.nix
        └── player.nix
```

## Quick start (from a local checkout)

The reference host imports the framework from this checkout. From the repository root, check the merged split configuration with your local inputs, then stage it for the next boot.

```bash
nix eval --no-write-lock-file --json ./templates/default#nixosConfigurations.nixos.config \
  --apply "$(cat tests/split-gaming.nix)" &&
sudo nixos-rebuild boot --flake ./templates/default#nixos
```

The check prints derivation paths for both profiles and stops on a reference-policy mismatch. Intentional local changes may require reviewing the failed assertion. Preserve your local lockfile and overrides. Keep a known-good generation.

Reboot after the build succeeds. Select the new **daily** specialisation for player and verify the [gaming settings](../../docs/pipeline/GAMING-AB.md). The top level is **paranoid** for ghost. A plain `switch` from daily can replace the live configuration and try to unmount the current home during the session.

## Forking/adapting this template

To use this as a starting point for your own machine:

1. **Copy the template** to your own flake repo:
   ```bash
   cp -r templates/default/* /your/new/nixos-config/
   ```

2. **Keep or override the default storage model**:
   - If you follow the framework install conventions, no storage edits are
     required: boot label `NIXBOOT`, encrypted root partlabel `NIXCRYPT`,
     Btrfs subvolumes `@nix`, `@persist`, `@log`, and optional `@swap`
   - If your machine differs, override `myOS.storage.*` directly in the
     host config

4. **Adjust hardware** in `hosts/nixos/hardware-target.nix`:
   - CPU microcode (AMD vs Intel)
   - Kernel modules for your hardware

5. **Optional**: Rename accounts, add/remove users

## Framework boundary

Files in this directory are **deployment-specific**:
- User account definitions (`accounts/*.nix`)
- Storage device overrides and hardware quirks (`hosts/nixos/`)
- Hostname and system-specific wiring

Framework code (reusable across instances) lives at repo root:
- `modules/` — NixOS modules library
- `profiles/` — paranoid/daily profile definitions
- `lib/` — shared functions and builders

## Relationship to workstation template

- `templates/default/` — Full paranoid + daily reference template
- `templates/workstation/` — Minimal starter for integrators who want
  only the daily profile without the paranoid/daily split

## See also

- Framework options: `docs/CUSTOMIZATION.md`
- Installation: `docs/pipeline/INSTALL-GUIDE.md`
- Policy: `docs/maps/PROFILE-POLICY.md`
