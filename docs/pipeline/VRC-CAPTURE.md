# VRChat diagnostic run

Use the daily boot and player session. This workflow measures the current setup. Keep the current driver, caches, launch options, resolution, power settings and security controls. Save work first. Stop at the first severe stall or visual corruption. Avoid deliberately provoking a crash.

From the framework checkout, run as your ordinary gaming account.

```bash
cd "$(git rev-parse --show-toplevel)" &&
python3 -B scripts/vrc-diag.py --system-journal
```

Python 3.10+ and the adjacent frametimes.py are required. Missing utilities reduce coverage. The optional flag requests sudo authentication before each stage and reads the system journal with cached credentials. Only the journal query uses elevated access. Omit it for user-visible messages only. Missing coverage is inconclusive. No settings are changed or files uploaded. Reports include timestamps, package and hardware details, selected flags and counters. The boot ID stays in a separate local file.

## Stages

Wait for each prompt before preparing the next stage. Enter starts, s skips, q finishes. A short countdown allows focus to return to the relevant window. Captures save progress approximately every ten seconds. Use a separate timer if the terminal is hidden. Answer the symptom questions for that stage only. Enter means unknown.

1. **Idle, 45 seconds.** Leave Steam idle on Library with no downloads. Close VRChat, WayVR, Discord, VRCX, Anki, Firefox and optional overlays. Disconnect the Quest. Leave system services alone.
2. **Apps, 45 seconds.** Add Firefox with one ordinary tab, Discord with your existing acceleration setting, VRCX and Anki. Keep Steam. No video or sharing. Prefer no call during the baseline. Scroll Firefox, change VRCX tabs, open Anki's deck browser, and invoke Spectacle once with Print Screen. Cancel without saving. Note missing windows and any need to switch focus to refresh.
3. **Desktop, 180 seconds.** Keep those apps. Start desktop VRChat normally. Pick a familiar private world, same avatar, fixed viewpoint, mirrors off. Wait at least two minutes after assets finish loading. For the first minute stay still. For the second follow a repeatable short route and look around. In the last minute repeat the apps and Spectacle checks with VRChat still open. Return to the starting viewpoint. This mixed run is for symptoms, not a clean FPS comparison.
4. **Headset, 180 seconds.** Exit VRChat fully. Connect Quest 2 to WiVRn and open WayVR as usual. Launch VRChat in VR with the same scene and apps. Warm up again. Repeat the first two minutes. In the final minute interact with the same windows through WayVR while seated. Skip any awkward screenshot or movement test. Keep headset refresh, runtime resolution and network conditions constant.

Enter numeric values only when known. Target Hz is the intended presentation rate, not measured game FPS. Report per-eye resolution only if known. Missing CSV is fine. Give a path only for a real per-frame VRChat MangoHud CSV. The script imports the results through the repository analyzer. It does not inject an overlay or start frame logging. See [frame logging and controlled comparisons](GAMING-AB.md#frame-measurements).

## Interpretation and follow-up

- Share only the desired report.json under ~/VRChat-Diagnostics/. Keep boot-id.local private. Inspect locally if hardware details are sensitive. The latest interrupted checkpoint can have complete=false.
- If a restart was necessary, run `sudo -v && python3 -B scripts/vrc-diag.py --system-journal --previous-boot` from the repository before another reboot. This creates a separate report for up to the last ten minutes ending at the last visible previous-boot message. Persistent journal data may be unavailable.
- Journal counts cover the capture and a separate preceding five-minute window for each game launch. Windows can overlap. Do not sum them. Counts are message matches and may duplicate events. Encoder matches are evidence to inspect alongside GPU encoder load. Silence does not identify the codec.
- GPU and PCIe rows begin with elapsed seconds. A missing process parent may reflect sandboxing. RSS can double-count shared memory. Thread keys are Linux scheduling policy number / real-time priority. Counters are cumulative. Compare deltas within the same process lifetime. Disk swap occupancy, ZRAM block counters and system-wide swap page counts do not establish exact per-device swap traffic.
- WayVR values are an estimate from simple configuration entries. Complex syntax, saved settings and an already running process can disagree. Neither this estimate nor WiVRn defaults prove live behavior. Verify the headset view and the server stream logs.
- To isolate a problem, use `--mode desktop` or `--mode headset` with `--seconds 240` and one change per comparison. Try Discord closed versus open, or mirror off versus on. Hold WayVR open in every headset trial. For clean frame measurements stay in VRChat throughout. Do not combine gameplay with window switching or screenshots. Compare against the same warm route, never two unrelated public instances.
- Capture is observational. It cannot prove causation, input-to-photon latency, boot recovery, firewall reachability, private file scanning coverage or the overhead of individual kernel protections. Use the [acceptance checks](../maps/AUDIT-STATUS.md) separately.
