# nix eval --impure --json --file tests/gaming-policy.nix
let
  daily = overrides: import ./lib/eval-cache.nix {
    profile = "daily";
    extraModules = [ overrides ];
  };
  get = result: key: let x = result.${key}; in assert x.ok; x.value;
  check = { vr, discover, overrides, steam ? true, gamescope ? true }:
    let
      val = get (daily overrides);
      ports = val "vr.interfacePorts";
      lan = val "myOS.vr.lanInterfaces";
      has = port: list: builtins.elem port list;
      rules = iface:
        let
          local = builtins.elem iface lan;
          r = ports.${iface} or { allowedUDPPorts = []; allowedTCPPorts = []; };
        in (has 9757 r.allowedTCPPorts == (vr && local))
        && (has 9757 r.allowedUDPPorts == (vr && local))
        && (has 5353 r.allowedUDPPorts == (discover && local));
      sys = val "boot.kernel.sysctl";
    in
    assert !(val "vr.scopeViolation");
    assert val "programs.steam.enable" == steam;
    assert val "programs.gamescope.enable" == gamescope;
    assert !(val "gaming.globalWsi");
    assert val "gaming.wrapperWsi" == (if gamescope then "1" else null);
    assert !vr || val "vr.steam" == steam;
    assert !vr || (has "--no-publish-service" (val "vr.flags") == (!discover));
    assert val "services.wivrn.enable" == vr;
    assert val "myOS.vr.lanDiscovery.enable" == discover;
    assert val "services.avahi.enable" == discover;
    assert !vr || !(val "services.avahi.openFirewall");
    assert !vr || !(val "services.wivrn.openFirewall");
    assert !vr || (val "vr.publishDisabled" == (!discover));
    assert !vr || (val "vr.userPublishDisabled" == (!discover));
    assert !discover || val "services.avahi.allowInterfaces" == lan;
    assert !(has "@users" (val "vr.memlockDomains"));
    assert has "@realtime" (val "vr.memlockDomains") == vr;
    assert !(has 5353 (val "networking.firewall.allowedUDPPorts"));
    assert !(has 9757 (val "networking.firewall.allowedUDPPorts"));
    assert !(has 9757 (val "networking.firewall.allowedTCPPorts"));
    assert builtins.all rules (lan ++ builtins.attrNames ports);
    assert !(builtins.elem (sys."kernel.sched_rt_runtime_us" or null) [ (-1) "-1" ]);
    assert !(builtins.elem (sys."kernel.split_lock_mitigate" or null) [ 0 "0" false ]);
    true;
  rejected = overrides: assert get (daily overrides) "vr.scopeViolation"; true;
in {
  globalRange = rejected { networking.firewall.allowedUDPPortRanges = [{ from = 5300; to = 5400; }]; };
  outsideStream = rejected { networking.firewall.interfaces.wan0.allowedTCPPortRanges = [{ from = 9757; to = 9757; }]; };
  outsideDiscovery = rejected { networking.firewall.interfaces.wan0.allowedUDPPorts = [ 5353 ]; };
  trustedLink = rejected { networking.firewall.trustedInterfaces = [ "wan0" ]; };
  manualTrust = rejected {
    myOS.vr.lanDiscovery.enable = false;
    myOS.vr.lanInterfaces = [ "lan0" ];
    networking.firewall.trustedInterfaces = [ "lan0" ];
  };
  manualLeak = rejected {
    myOS.vr.lanDiscovery.enable = false;
    myOS.vr.lanInterfaces = [ "lan0" ];
    networking.firewall.interfaces.lan0.allowedUDPPorts = [ 5353 ];
  };
  desktop = check { vr = false; discover = false; overrides.myOS.gaming.vr.enable = false; };
  manual = check { vr = true; discover = false; overrides.myOS.vr.lanDiscovery.enable = false; };
  standalone = check {
    vr = true;
    discover = true;
    steam = false;
    gamescope = false;
    overrides.myOS.gaming = { steam.enable = false; gamescope.enable = false; };
  };
  discovery = check {
    vr = true;
    discover = true;
    overrides.myOS.vr.lanInterfaces = [ "lan0" "lan1" ];
  };
}
