# nix eval --json ./templates/default#nixosConfigurations.nixos.config --apply "$(cat tests/split-gaming.nix)"
p:
let
  d = p.specialisation.daily.configuration;
  baseline = c:
    c.nix.settings.sandbox == true && c.nix.settings.require-sigs
    && builtins.all (user: user == "root") c.nix.settings.trusted-users
    && c.networking.firewall.enable && c.networking.firewall.trustedInterfaces == [ "lo" ];
  # Check the merged reference host, including specialisation inheritance.
  # These are regression checks, not restrictions on custom deployments.
  all = builtins.all;
  has = builtins.elem;
  shared = c:
    let sys = c.boot.kernel.sysctl; in
    all (key: (sys.${key} or null) == null)
      [ "kernel.sched_rt_runtime_us" "kernel.sched_cfs_bandwidth_slice_us" "kernel.split_lock_mitigate" ]
    && all (arg: has arg c.boot.kernelParams)
      [ "slub_debug=FZP" "page_poison=1" "slab_nomerge" "page_alloc.shuffle=1" "debugfs=off" ]
    && sys."vm.page-cluster" == 0 && sys."vm.watermark_scale_factor" == 125
    && sys."vm.watermark_boost_factor" == 0
    && c.security.apparmor.enable
    && builtins.match ".*apparmor,.*bpf.*" (builtins.concatStringsSep "," c.security.lsm) != null
    && c.services.pipewire.enable && !c.services.pipewire.jack.enable
    && builtins.any (pkg: pkg.outPath == c.services.pipewire.package.jack.outPath)
      c.environment.systemPackages
    && c.qt.enable && c.qt.platformTheme == "kde" && c.qt.style == "breeze"
    && all (home: !home.stylix.targets.qt.enable) (builtins.attrValues c.home-manager.users)
    && !c.myOS.security.secureBoot.enable && !c.myOS.security.tpm.enable
    && !(c.environment.sessionVariables ? ENABLE_GAMESCOPE_WSI)
    && !(c.programs.gamescope.env ? ENABLE_GAMESCOPE_WSI)
    && all (job: let name = "clamav-${job}-scan"; in
      has "timers.target" c.systemd.timers.${name}.wantedBy
      && c.systemd.services.${name}.serviceConfig.UMask == "0077"
    ) [ "deep" "impermanence" ];
  gaming = c: expected: all (value: value == expected) [
    c.myOS.gaming.enable c.programs.steam.enable c.programs.steam.gamescopeSession.enable
    c.programs.gamemode.enable c.programs.gamescope.enable c.services.wivrn.enable
    c.myOS.vr.lanDiscovery.enable c.services.avahi.enable
  ];
  lan = d.myOS.vr.lanInterfaces;
  avahi = d.services.avahi;
  server = d.systemd.user.services.wivrn;
  hasVrLimit = c: domain: kind: builtins.any (l:
    l.domain == domain && l.type == kind && l.item == "memlock" && l.value == "unlimited"
  ) c.security.pam.loginLimits;
  wrappers = [ "gamemoded" "gamescope" ];
  restricted = name:
    let w = d.security.wrappers.${name}; in
    w.enable && w.owner == "root" && w.group == "gamemode"
    && w.permissions == "0750"
    && w.capabilities == (if name == "gamemoded" then "cap_sys_nice+ep" else "cap_sys_nice+pie");
  inGroup = user: builtins.elem "gamemode" d.users.users.${user}.extraGroups;
  file = d.home-manager.users.player.xdg.configFile."wayvr/conf.d/zzz-player-vram.yaml";
in
assert baseline p && baseline d;
assert shared p && shared d;
assert p.security.auditd.enable && !d.security.auditd.enable;
assert p.myOS.security.auditRules.enable && !d.myOS.security.auditRules.enable;
assert p.systemd.services ? audit-rules-nixos && d.security.audit.rules == [];
assert all (key: builtins.any (rule: builtins.match ".* -k ${key}" rule != null)
  p.security.audit.rules) [ "setuid" "setgid" "kernel_modules" "mounts" "identity"
  "scope" "logins" "session" "network_modifications" "time_change" "delete" "perm_mod" ];
assert gaming p false && gaming d true;
assert p.boot.kernel.sysctl."vm.swappiness" == 180 && d.boot.kernel.sysctl."vm.swappiness" == 60;
assert all (arg: has arg p.boot.kernelParams && !(has arg d.boot.kernelParams))
  [ "init_on_alloc=1" "init_on_free=1" "pti=on" ];
assert !avahi.openFirewall && !d.services.wivrn.openFirewall;
assert lan != [] && avahi.settings.server.allow-interfaces == lan;
assert avahi.settings.server.use-ipv4 && !avahi.settings.server.use-ipv6;
assert all (name: let rule = d.networking.firewall.interfaces.${name}; in
  has 9757 rule.allowedTCPPorts && has 9757 rule.allowedUDPPorts && has 5353 rule.allowedUDPPorts
) lan;
assert d.services.wivrn.steam.enable && d.services.wivrn.autoStart && has "default.target" server.wantedBy;
assert !(has "--no-publish-service" d.services.wivrn.extraServerFlags);
assert server.serviceConfig.LimitRTPRIO == 99 && server.serviceConfig.LimitMEMLOCK == "infinity";
assert all (kind: hasVrLimit d "@realtime" kind && !(hasVrLimit p "@realtime" kind)) [ "soft" "hard" ];
assert all (c: all (kind: !(hasVrLimit c "@users" kind)) [ "soft" "hard" "-" ]) [ p d ];
assert p.environment.persistence."/persist".users ? ghost;
assert !(d.environment.persistence."/persist".users ? ghost);
assert !(d.systemd.services ? "persist-persist-home-ghost-.zsh_history");
assert builtins.all (g: !(builtins.elem g p.users.users.player.extraGroups)) [ "gamemode" "realtime" ];
assert builtins.elem "realtime" d.users.users.player.extraGroups;
assert p.users.users.player.hashedPassword == "!" && d.users.users.ghost.hashedPassword == "!";
assert p.myOS.profile == "paranoid" && d.myOS.profile == "daily";
assert !(p.home-manager.users ? player) && !(d.home-manager.users ? ghost);
assert builtins.all (name: !(builtins.hasAttr name p.security.wrappers)) wrappers;
assert builtins.all restricted wrappers && inGroup "player" && !(inGroup "ghost");
assert !(p.environment.etc ? "wivrn/config.json");
assert d.services.wivrn.enable && !d.services.wivrn.config.enable;
assert builtins.fromJSON d.environment.etc."wivrn/config.json".text == {
  encoder = { encoder = "nvenc"; codec = "h265"; };
};
assert builtins.elem "-DWIVRN_USE_NVENC:BOOL=TRUE" d.services.wivrn.package.cmakeFlags;
assert file.enable && file.text == "screen_render_down: true\nscreen_max_height: 900\n";
{
  daily = d.system.build.toplevel.drvPath;
  paranoid = p.system.build.toplevel.drvPath;
}
