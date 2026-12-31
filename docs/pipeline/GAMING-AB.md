# Daily gaming validation

Use a disposable checkout with the consumer's locked dependencies. The framework has no committed lock. Record the resolved revision of every input, including the framework. Compare A and B with identical dependency revisions. Check that the consumer actually imports the patched checkout. Keep the previous boot generation and back up mutable data. A generation rollback does not restore user settings.

From the framework root, run these checks before activating anything.

```sh
nix eval --impure --json --file tests/gaming-policy.nix
nix eval --no-write-lock-file --json ./templates/default#nixosConfigurations.nixos.config --apply "$(cat tests/split-gaming.nix)"
bash tests/run.sh --layer static
python3 -m unittest discover -s tests -p 'test_frametimes.py'
```

The first check expects four valid profiles and six rejected overrides, all reported as true. It evaluates selected options in a synthetic host. The second checks both split system derivations, account locks, persistence, Nix trust, scanner timers, kernel settings, gaming services, LAN discovery, VR limits, wrappers and player defaults. It checks the reference policy and can flag deliberate local variations. See the [split host boot instructions](../../templates/default/README.md#quick-start-from-a-local-checkout). Also evaluate the standalone template against the checkout with `nix eval --no-write-lock-file --override-input hardening "path:$PWD" ./templates/workstation#nixosConfigurations.workstation.config.system.build.toplevel.drvPath`.

The WiVRn assertion checks merged NixOS firewall ports, ranges and trusted interfaces. A trusted non-loopback interface can bypass port restrictions, so only declared LAN links with discovery enabled may be trusted when WiVRn runs. Prefer specific ports. Consumers with other trusted links must review those grants before upgrading. Custom nftables rules, including the separate WireGuard path, need independent inspection.

The root flake check alone only checks required files. Build the actual host from its own flake, substituting its output name for HOST. Keep any existing input overrides.

```sh
nix build --no-link --no-write-lock-file '.#nixosConfigurations.HOST.config.system.build.toplevel'
nix build --no-link --no-write-lock-file '.#nixosConfigurations.HOST.config.specialisation.daily.configuration.system.build.toplevel'
```

The second command applies to split hosts only. Inspect both boot entries and test recovery before retiring A. Boot each candidate cleanly. Removing a sysctl assignment during a live switch may leave its previous value active.

## Policy checks on the target

- Check the active profile, account lock status, wheel groups, home mounts, persistence and cross-profile access using TEST-PLAN.md. Keep Steam, gamescope, WiVRn and Avahi off in paranoid.
- On daily, read `sysctl kernel.sched_rt_runtime_us kernel.sched_rt_period_us`. Require positive runtime below period. Inspect `/proc/sys/kernel/split_lock_mitigate` where present and check kernel logs for actual split-lock warnings. Inspect cgroup cpu.max and cpu.stat before attributing anything to CPU quotas.
- Check the active firewall using `sudo nft list ruleset` or `sudo iptables-save` and `sudo ip6tables-save`, as appropriate. Check the exact ingress interface of every UDP 5353 and TCP/UDP 9757 accept rule, ranges and trusted interfaces included. Verify discovery and connection from the intended LAN, then verify no advertisement or connection on a second controlled network. A bound socket alone cannot prove reachability. Mullvad local-network policy may independently prevent access.
- Repeat with manual pairing and with VR disabled as described in FEATURES.md. Manual pairing keeps LAN 9757 and removes Avahi. Desktop-only should have neither VR rule, WiVRn nor the VR memlock grant. Confirm a working Steam launch in all cases. Check headset streaming and audio only if used. The Steam wrapper imports OpenXR for VR but no longer sets a literal `$XDG_RUNTIME_DIR` path through `extraEnv`. If a specific title loses runtime access, check the WiVRn dashboard launch command and apply it only to that title. Keep WayVR running for headset comparisons. Check desktop text readability and verify the 900p file after restarting WayVR.
- If a regression appears, select the previous generation in the boot menu. Revert the patch in the source and rebuild. Undo per-title launch strings, in-game settings and temporary measurement packages separately.

- In the split template, run `stat -c '%a %U %G %n' /run/wrappers/bin/{gamescope,gamemoded}` on daily. Expect 750, root and gamemode. Confirm player membership with `id -nG`. Other accounts lose access to these privileged wrappers. Do not add users to gamemode solely to pass a test.
### Verify the headset encoder

The split NVIDIA host defaults to NVENC/H.265 for the GTX 1060 and Quest 2. The standalone template leaves selection automatic. WiVRn 26.11 [loads](https://github.com/WiVRn/WiVRn/blob/v26.11/server/driver/configuration.cpp#L90-L179) the singular `encoder` object in `/etc/wivrn/config.json` before the dashboard file. A user encoder value replaces the whole object. Explicit NixOS `services.wivrn.config.enable` uses a separate file and bypasses these defaults. Keep it off here.

While connected, check locally as the player. The first command shows the default. The second looks for actual stream choices. A missing log line is inconclusive.

```sh
cat /etc/wivrn/config.json
journalctl --user -b -u wivrn.service --no-pager -o cat |
  grep -Ei 'nvenc|vaapi|x264|vulkan.*encod|h26[45]|av1|hardware accelerated codec' | tail -25
```

Check each eye and any alpha stream. A failed probe followed by x264 means software encoding. Hardware utilization alone cannot identify a codec. The [encoder selector](https://github.com/WiVRn/WiVRn/blob/v26.11/server/encoder/encoder_settings.cpp#L225-L281) tries an explicit codec before consulting headset preferences. Check other headsets before using this default. Leave bit depth, resolution and bitrate unchanged for comparisons. Measure encoder and decoder misses, artifacts, GPU memory and controller response. Automatic selection may already be identical.

For an automatic-selection comparison set `environment.etc."wivrn/config.json".text = "{}";` in the daily host and rebuild. Restore any dashboard encoder override separately after testing. Dashboard saves can retain a copy of merged values. Back up the user file first. Never remove the pairing database. Restart WiVRn between runs while disconnected.

## Trade-offs to check

- At a fixed aspect ratio, 900p has 56.25% more pixels than 720p when both
  caps bind. This can improve text clarity and increase texture pressure.
  It does not predict total VRAM use. Compare the same captured screens.
- Kernel RT throttling leaves time for other work but can delay an overloaded
  real-time thread. Check audio and compositor deadlines. On systems with
  split-lock detection, mitigation may stall a process that triggers it.
- [Gamescope 3.17.3](https://github.com/ValveSoftware/gamescope/blob/3.17.3/src/steamcompmgr.cpp#L10622) sets the WSI hint for nested children itself. A direct Steam
  launch outside Gamescope no longer gets it. The hint does not install a layer.
- Keep Discord's acceleration preference in its existing user settings. A
  forced Chromium GPU switch also affects other features such as video.
  Check screen sharing and CPU use separately from VRAM.

## Frame measurements

Record GPU model and PCI ID, driver, CPU, display mode, refresh, compositor, game build, Proton build, backend, world version, avatar set and settings. Do not share raw system information or session logs. Keep shader caches intact. Separate first visits from warmed runs. Avoid combining first visits with the warm sample.

1. Use a private instance and the same avatar, camera path, mirror position and consenting participants. Repeat with a solo scene, fixed group, and a separate avatar-arrival test. Uncontrolled public lobbies are exploratory only.
2. Compare original and patched daily generations first. Then change one setting per comparison. Run A-B-B-A and B-A-A-B with equal warm-up and capture duration, targeting at least 10,000 frames per run. Repeat interrupted runs. Compare run medians and spread separately for each scene. Treat sub-noise differences as inconclusive.
3. If permitted by the game and supported by the runtime, temporarily add MangoHud in the daily host only using `programs.steam.extraPackages = [ pkgs.mangohud ];` in a module receiving pkgs. Check the overlay actually works. Create a private output folder with `install -d -m 700 "$HOME/vrc-bench"`. Use Steam launch options below and toggle recording with the configured hotkey (normally left Shift + F2). Use the same instrumentation for A and B. Never bypass anti-cheat.
4. Check that summed frame time approximates the wall-clock recording duration. Reject interval-sampled logs and captures of the launcher or compositor. A frame budget of 16.667 ms represents 60 Hz. Use 1000 divided by the intended presentation rate. Run the analyzer in the framework checkout using Python 3.

```text
MANGOHUD_CONFIG="log_interval=0,output_folder=$HOME/vrc-bench" mangohud %command%
```

```sh
python3 scripts/frametimes.py --budget-ms 16.667 "$HOME"/vrc-bench/*.csv
```

Use raw MangoHud 0.8.4 CSVs. The analyzer checks increasing nanosecond timestamps and rejects runs if summed intervals differ from elapsed time by more than 2%. This tolerance catches gross sampling errors. It cannot prove the game supplied every frame or that the right process was logged. Lows use 1000 divided by the mean of the slowest 1% or 0.1% of frame times, rounded up to whole frames. Percentiles use nearest rank. Ten frames determine the 0.1% low at 10,000 frames. Inspect individual spikes. Presentation intervals cannot measure input-to-photon latency. Use synchronized high-speed camera measurements for that claim. For a headset also log compositor misses, reprojection, encode, transport and decode times separately.

## Isolate the limiting resource

- On NVIDIA try `nvidia-smi dmon -s pucmt -d 1` during matched runs. Unsupported counters are unknown. Compare framebuffer use, PCIe traffic, clocks, temperatures and utilization with stutters. Check `vmstat 1`, `swapon --show`, `zramctl` and memory pressure in /proc/pressure/memory. System swap cannot add VRAM. One-second samples miss short events and traffic alone cannot identify evictions.
- For DXVK only, a separate diagnostic run with `DXVK_HUD=devinfo,frametimes,memory,compiler %command%` distinguishes compilation activity from steady pressure. Confirm the backend first. D3D12 uses VKD3D-Proton. Avoid stacking overlays or changing synchronization and shader settings together.
- Compare current MSAA to 2x then off. Separately compare mirror resolution to Half. If crowd arrivals dominate, try minimum displayed rank Medium, then separately a maximum shown count of six. Test a 10–15 m distance separately and record friend exemptions. Compare Low and Medium quality in separate runs. Culling hides renderers without guaranteeing asset eviction. Rejoin for load-policy comparisons. Try the 300 MB uncompressed avatar ceiling separately. It is a per-avatar size filter, not a graphics memory quota. Restore visibility if social interaction suffers.
- If GPU-bound in desktop mode, compare native output to lower internal resolution, then compare nested Gamescope at matched resolution. Keep refresh, cap and VSync fixed. Evaluate image quality and latency. Compare GameMode on and off separately, checking governor, temperature and sustained clocks. In headset mode test the runtime's render scale independently of the desktop spectator window.
- Retain changes only when repeated gains exceed run variation without unacceptable security, latency, stability, audio, thermal or social costs. No benchmark result is bundled with this procedure.
