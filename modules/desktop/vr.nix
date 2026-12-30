# VR option declarations and shared config
{ config, lib, pkgs, ... }:
let
  vr = config.myOS.vr;
  lanIfaces = vr.lanInterfaces;
  # Policy: do NOT use services.wivrn.openFirewall. Upstream opens 9757 on EVERY
  # interface. We bind to `myOS.vr.lanInterfaces` only via networking.firewall.interfaces.
  wivrnPort = 9757;
  perIfaceFirewall = lib.genAttrs lanIfaces (_: {
    allowedTCPPorts = [ wivrnPort ];
    allowedUDPPorts = [ wivrnPort ] ++ lib.optional vr.lanDiscovery.enable 5353;
  });
in {
  options.myOS.vr = {
    # WiVRn's upstream nixpkgs module enables Avahi and service publishing
    # without mkDefault, which would broadcast mDNS service records on every reachable
    # LAN. This knob gates that behaviour so the daily profile only broadcasts when
    # explicitly opted in. When OFF (default): connect the headset by typing the host's
    # IP manually in WiVRn's headset app. When ON: avahi advertises on the declared
    # LAN interfaces only (not everywhere).
    lanDiscovery.enable = lib.mkOption {
      type = lib.types.bool;
      default = false;
      description = ''
        Allow WiVRn to advertise itself via mDNS/avahi on the LAN so VR headsets
        auto-discover the host. Default: OFF. When OFF, the headset connects by
        entering the host IP manually. When ON, advertising is scoped to
        `myOS.vr.lanInterfaces` only (not all interfaces).
      '';
    };
    lanInterfaces = lib.mkOption {
      type = lib.types.listOf lib.types.str;
      default = [ config.myOS.networking.primaryInterface ];
      defaultText = lib.literalExpression "[ config.myOS.networking.primaryInterface ]";
      description = ''
        LAN interfaces where WiVRn (TCP/UDP 9757) is reachable. The firewall opens
        9757 ONLY on these interfaces, and if `lanDiscovery.enable = true` avahi
        advertises on these interfaces only.
      '';
    };
  };

  # VR stack activates only when myOS.gaming.vr.enable is true. This
  # knob is declared in modules/desktop/gaming.nix and defaults to
  # config.myOS.gaming.enable, so paranoid (gaming off) stays clean
  # while daily (gaming on) lights up wivrn + avahi policy.
  config = lib.mkIf (config.myOS.gaming.enable && config.myOS.gaming.vr.enable) {
    users.groups.realtime = {};

    security.pam.loginLimits = [
      # Keep the existing limit for VR accounts only. The reference player
      # already belongs to realtime for compositor scheduling.
      { domain = "@realtime"; type = "soft"; item = "memlock"; value = "unlimited"; }
      { domain = "@realtime"; type = "hard"; item = "memlock"; value = "unlimited"; }
      # Realtime priority perms
      { domain = "@realtime"; type = "soft"; item = "rtprio"; value = "99"; }
    ];

    # WiVRn
    services.wivrn = {
      enable = true;
      autoStart = true;
      steam.enable = config.myOS.gaming.steam.enable;
      extraServerFlags = lib.optional (!vr.lanDiscovery.enable) "--no-publish-service";
      openFirewall = false;  # see `networking.firewall.interfaces` below
      package = (pkgs.wivrn.override { cudaSupport = config.myOS.gpu == "nvidia"; });
      config.json = {
        encoders = [
          {
            encoder = if config.myOS.gpu == "nvidia" then "nvenc" else "vaapi";
            codec = "h265";
          }
        ];
      };
    };

    # Allow inbound WiVRn (TCP/UDP 9757) on declared LAN interfaces ONLY.
    networking.firewall.interfaces = perIfaceFirewall;

    systemd.user.services.wivrn = {
      serviceConfig = {
        Nice = -10;
        LimitRTPRIO = 99;
        LimitMEMLOCK = "infinity";
      };
    };

    # Avahi's firewall helper opens UDP 5353 globally, independently
    # of the daemon's allowlist. Use perIfaceFirewall above instead.
    services.avahi = {
      openFirewall = false;
      enable = lib.mkIf (!vr.lanDiscovery.enable) (lib.mkForce false);
      settings.server = lib.mkIf vr.lanDiscovery.enable {
        allow-interfaces = lanIfaces;
        use-ipv4 = true;
        use-ipv6 = false;
      };
      # WiVRn sets both to false even when discovery is disabled.
      settings.publish = lib.mkIf (!vr.lanDiscovery.enable) {
        disable-publishing = lib.mkForce true;
        disable-user-service-publishing = lib.mkForce true;
      };
    };

    # Other
    environment.systemPackages = with pkgs; [
      wayvr # Overlay
    ];
  };
}
