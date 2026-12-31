# AUDITS

Canonical audit surface: what has been checked, what is only statically verified, what still needs runtime proof, and what is intentionally deferred.

## Audit status summary
- repo structure and file-role pass: complete
- governance/navigation pass: complete
- explicit policy propagation pass across top-level truth surfaces: complete
- docs truth-surface alignment pass: complete
- sandbox-core correctness pass: complete
- browser split correction pass: complete
- machine-id policy correction pass: complete
- staged WireGuard documentation pass: complete
- helper-script responsibility pass: complete
- current-stage pipeline pass: complete
- runtime validation on target hardware: not complete

## Validation ledger
| surface | state | validation mode | canonical locations | notes |
|---|---|---|---|---|
| shared sandbox core | implemented | static review | `modules/security/sandbox-core.nix`, `modules/security/browser.nix`, `modules/security/sandboxed-apps.nix` | shared constructor, explicit relaxations, cleared environment |
| daily Firefox enterprise-policy path | implemented | static review | `modules/security/browser.nix`, `docs/governance/PROJECT-STATE.md`, `docs/pipeline/TEST-PLAN.md` | normal Firefox path, not arkenfox-managed |
| paranoid `safe-firefox` arkenfox-derived baseline | implemented | static review | `modules/security/browser.nix`, `modules/security/arkenfox/user.js`, `docs/governance/PROJECT-STATE.md`, `docs/pipeline/TEST-PLAN.md` | wrapper + vendored arkenfox + repo overrides |
| Tor Browser / Mullvad Browser wrapper path | implemented+manual | static review | `modules/security/browser.nix`, `docs/pipeline/TEST-PLAN.md`, `docs/pipeline/POST-STABILITY.md` | upstream browser model kept; wrapper compatibility still needs runtime trials |
| daily Electron wrappers | deferred | source inspection | `modules/security/sandboxed-apps.nix` | The shared constructor exists. This module installs no apps pending crash resolution. Check any template-specific wrapper separately. |
| staged self-owned WireGuard path | implemented | static review | `modules/security/wireguard.nix`, `modules/security/networking.nix`, `docs/pipeline/INSTALL-GUIDE.md`, `docs/pipeline/TEST-PLAN.md` | present in repo, off by default |
| paranoid audit subsystem | implemented | static review | `modules/security/base.nix`, `profiles/paranoid.nix`, `docs/pipeline/TEST-PLAN.md`, `docs/pipeline/RECOVERY.md` | `security.audit` + `auditd` are baseline on paranoid |
| repo custom audit rules | deferred | static review | `modules/security/base.nix`, `modules/core/options.nix`, `docs/pipeline/POST-STABILITY.md`, `docs/pipeline/TEST-PLAN.md` | intentionally defaulted off pending upstream fix and live revalidation |
| AppArmor framework baseline | implemented+manual | static review | `modules/security/base.nix`, `docs/pipeline/TEST-PLAN.md`, `docs/pipeline/POST-STABILITY.md` | framework + D-Bus mediation only; no custom profile library yet |
| ClamAV + AIDE monitoring path | implemented | static review | `modules/security/scanners.nix`, `docs/pipeline/TEST-PLAN.md`, `docs/pipeline/RECOVERY.md` | timers/services still need live validation |
| Flatpak + Flathub + portals | implemented | static review | `modules/security/flatpak.nix`, `docs/pipeline/TEST-PLAN.md`, `docs/governance/PROJECT-STATE.md` | containment for relatively trusted GUI apps, not hostile-software guarantee |
| VM tooling layer + workflow classes | implemented | static review | `modules/security/vm-tooling.nix`, `docs/governance/PROJECT-STATE.md`, `docs/pipeline/TEST-PLAN.md`, `docs/pipeline/POST-STABILITY.md` | host-side automation present; guest templates still need runtime proof |
| profile-user binding | implemented | static review | `modules/core/users.nix`, `modules/security/user-profile-binding.nix` | enforced via account locking; PAM approach remains disabled |

## Claim ledger
- daily Firefox is configured through Firefox enterprise policies, not through the vendored arkenfox file
- paranoid Firefox uses the vendored arkenfox baseline plus repo overrides inside the sandboxed wrapper
- Tor Browser and Mullvad Browser are not rewritten into arkenfox-managed browsers; they keep their upstream privacy model and only receive local wrapper containment from this repo
- the paranoid audit baseline means the Linux audit subsystem and `auditd`; repo custom audit rules are a separate staged surface and are currently off by default
- Flatpak is treated here as a containment layer for relatively trusted GUI apps, not as the sandbox for hostile software
- same-kernel wrappers are not described here as VM-equivalent isolation

See [references](../governance/REFERENCES.md) and the [continuation prompt](../governance/OPTIMIZATION-PROMPT.md).

## Security and gaming review

The cumulative review starts at `10a6d2e`. Implementation and target verification have separate completion criteria.

- [x] `6b4aa2a` removed the obsolete initrd switch and checked TPM2 support directly. TPM enrollment remains staged.
- [x] `9b36c8f` scoped the 900p WayVR drop-in to the VR-enabled player.
- [x] `714b567` removed blanket scheduler overrides, narrowed memlock, separated discovery from pairing and scoped Gamescope and OpenXR integration.
- [x] `6e95803` restricted privileged split-host wrappers and removed the literal Steam socket override.
- [x] `9521f09` added elapsed-time checks for frame logs. Synthetic tests establish analyzer behavior only.
- [x] Follow-up review repaired standalone evaluation and added checks for merged firewall rules, account locking and daemon trust. The synthetic fixture cannot prove deployed policy.

- [x] Verified WiVRn 26.11 encoder parsing and generated the split NVIDIA host default. Removed the redundant Gamescope WSI environment override. Verified the inactive ghost persistence job and player gaming groups are absent from the opposite profile.
- [x] Corrected ClamAV argument separation and mount paths. Checked both generated scripts with a substitute command for each split profile.

### Open acceptance checks

- [ ] Complete the privacy-preserving capture tool. Keep boot ID local, record absolute capture bounds, count filtered journal events, report reserved/free GPU memory and identify GPU process families without publishing arguments. Separate ZRAM and disk swap counters, configuration files and effective WayVR behavior, operator inputs and observations. Accept absent frame logs and validate available logs with the existing analyzer. Missing sysctls or inaccessible journal data must remain unknown.
- [ ] Confirm NVENC/H.265 in live Quest 2 stream logs. Compare against automatic selection and check dashboard overrides before attributing any change to the new default.
- [ ] On both boots check scanner logs for inaccessible directories, actual coverage, contention and existing log permissions. The scanner retains its empty capability set. Do not grant broad read access to fix a coverage warning.
- [ ] Check for stale inactive home artifacts without deleting data. The mount checker reports failures but is not a login gate. Password locks do not revoke other authentication mechanisms.
- [ ] Review recovery media against the current hardware before using `scripts/remount.sh`. It contains example device paths, obsolete account paths and a machine-wide swap shutdown. Do not use it for a generation rollback.
- [ ] Runtime helpers using `config_value` can select synthetic profile expectations. Compare with the actual consumer and running units, particularly for optional gaming features.

Use [GAMING-AB](../pipeline/GAMING-AB.md) for commands, comparisons and rollback. Keep private locks and diagnostic traces local. Record the tested revision and residual uncertainty when closing each item.

- [ ] Compare consumer inputs and local overrides with the reviewed source. Build both complete systems, inspect activation, boot both profiles and exercise recovery. Check persistent homes, authentication, application isolation, Nix daemon settings and wrapper permissions after login.
- [ ] Verify both address families and alternate filters on the target, including manual pairing, discovery, VR disabled and a second interface. Check actual Steam OpenXR connectivity, Gamescope layer loading and direct launches.
- [ ] Measure WiVRn and compositor thread scheduling, locked memory, audio dropouts and starvation. Test whether narrower limits suffice before changing realtime group grants. Check split-lock events and quota throttling. Preserve mitigations, SLUB debugging and page poisoning pending isolated evidence and explicit risk review.
- [ ] Compare desktop and headset runs separately. Check WayVR file precedence after restart, readability and 900p stability. Prior lower-resolution recovery predates these commits. Correlate allocation failures, VRAM, PCIe transfers, RAM pressure, reclaim and ZRAM activity. Preserve current swap policy until repeated evidence warrants a change.
- [ ] Check KWin repaint in VRCX, Anki and Firefox with WiVRn disconnected too. Test Spectacle window creation, capture and crash logs separately. Keep the working Discord preference user-owned. Compare CPU, video sharing and Steam WebHelper costs without forcing global acceleration flags.
- [ ] Confirm active Proton, synchronization and graphics backend. Separate shader compilation from warm runs, avatar arrivals from mirror cost, and WiVRn encode from transport and compositor stalls. Compare GameMode and Gamescope independently. Report valid frame lows, tail times, misses and measured latency with uncertainty. No FPS or freeze-resolution claim is established.

## Runtime backlog
Still needs target-machine validation:
- daily first boot and recovery path
- paranoid `safe-firefox` runtime validation
- Tor Browser wrapper runtime matrix
- Mullvad Browser wrapper runtime matrix
- Electron app wrapper launch/file-chooser validation (template-specific apps)
- live VM class validation and guest-template refinement
- scanner timers/services and AIDE initialization flow

## Governance rules for future passes
- static review is not runtime proof
- staged features must not be described as baseline
- rejected surfaces must stay clearly rejected until reworked
- every implemented surface must live in exactly one of these states: baseline, staged, deferred, or rejected-for-baseline
- every document should describe only its own role and point elsewhere for the rest
