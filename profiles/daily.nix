{ config, lib, pkgs, ... }:
{
  # DAILY SPECIALISATION
  # Purpose: make every security weakening explicit by overriding the hardened base.
  myOS.profile = lib.mkForce "daily";
  myOS.gpu = lib.mkForce "nvidia";
  myOS.desktopEnvironment = lib.mkForce "plasma";

  # home-manager binding for daily-profile users is owned by the template's
  # accounts/*.nix files via myOS.users.<name>.homeManagerConfig.

  myOS.gaming = {
    enable = lib.mkForce true;          # master gate for the gaming stack
    controllers.enable = lib.mkForce true;
    # steam / gamescope / gamemode / vr default to gaming.enable so they
    # follow the master gate automatically.
  };

  # VR mDNS/avahi: broadcast WiVRn on the primary LAN so headsets auto-discover
  # the host. Disabled by default for privacy; the daily profile opts in because
  # VR without auto-discovery is a papercut every session.
  myOS.vr.lanDiscovery.enable = lib.mkForce true;

  myOS.storage.swap.enable = lib.mkForce true;

  # Daily networking features
  myOS.networking.wakeOnLan.enable = lib.mkForce true;
  myOS.networking.mullvadAppMode.enable = lib.mkForce true;

  # Relaxed privacy posture for compatibility
  myOS.privacy.posture = lib.mkForce "relaxed";

  myOS.security = {
    impermanence.enable = lib.mkForce true;
    agenix.enable = lib.mkForce true;
    persistMachineId = lib.mkForce true;
    machineIdValue = lib.mkForce null;
    allowSleep = lib.mkForce false;

    # Daily networking relaxes to Mullvad app mode for easier mobility.
    wireguardMullvad.enable = lib.mkForce false;

    # Daily relaxations: more compatible desktop path, weaker containment.
    sandbox.browsers = lib.mkForce false;
    sandbox.apps = lib.mkForce true;
    sandbox.vms = lib.mkForce false;
    sandbox.dbusFilter = lib.mkForce true;
    sandbox.x11 = lib.mkForce true;
    sandbox.wayland = lib.mkForce true;
    sandbox.pipewire = lib.mkForce true;
    sandbox.gpu = lib.mkForce true;
    sandbox.portals = lib.mkForce true;

    disableSMT = lib.mkForce false;
    usbRestrict = lib.mkForce false;
    # 150 made the kernel swap out live game memory (VRChat routinely sits at
    # 8-16GB) well before it needed to; zram already absorbs real overflow
    # cheaply, so there's no need to swap this eagerly on a gaming profile.
    swappiness = lib.mkForce 60;
    apparmor = lib.mkForce true;
    auditd = lib.mkForce false;
    lockRoot = lib.mkForce true;
    ptraceScope = lib.mkForce 1;

    kernelHardening = {
      # Zeroing every page on allocation taxes exactly the hot path VRChat
      # hammers (constant avatar texture/mesh alloc+free churn). Not worth it
      # on the gaming profile.
      initOnAlloc = lib.mkForce false;
      initOnFree = lib.mkForce false;
      slabNomerge = lib.mkForce true;
      pageAllocShuffle = lib.mkForce true;
      moduleBlacklist = lib.mkForce true;
      # PTI mitigates Meltdown, which only affects Intel CPUs. This host is
      # AMD (see hosts/nixos/hardware-target.nix: kvm-amd) — PTI buys zero
      # security benefit here and pays a page-table-switch cost on every
      # syscall/interrupt, which is brutal for VR frame timing.
      pti = lib.mkForce false;
      vsyscallNone = lib.mkForce true;
      oopsPanic = lib.mkForce false;
      moduleSigEnforce = lib.mkForce false;
      disableIcmpEcho = lib.mkForce false;
      kexecLoadDisabled = lib.mkForce true;
      sysrqRestrict = lib.mkForce true;
      modulesDisabled = lib.mkForce false;
      ioUring = lib.mkForce 1;
    };

    hardenedMemory.enable = lib.mkForce false;
    # Shared bootloader/initrd stage controls remain staged until first successful
    # encrypted boot and recovery validation.
    secureBoot.enable = lib.mkForce false;
    tpm.enable = lib.mkForce false;
  };

  # modules/desktop/gaming.nix is now imported unconditionally from
  # modules/desktop/base.nix and self-gated on myOS.gaming.enable.
}
