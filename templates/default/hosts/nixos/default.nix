{ config, lib, pkgs, inputs, ... }:
let
  system = "x86_64-linux";
  # Scope the privileged entry points to the template's gaming group.
  # Nixpkgs uses root:root with execute permission for everyone.
  schedulerWrapper = {
    group = lib.mkForce "gamemode";
    permissions = "0750";
  };
in {
  imports = [
    ./hardware-target.nix
    ../../accounts/ghost.nix
    ../../accounts/player.nix
    inputs.hardening.nixosModules.profile-paranoid
  ];

  # networking.hostName / time.timeZone are now applied by
  # modules/core/host.nix via myOS.host.* options.
  system.stateVersion = "26.05";

  # GTX 1060 + Quest 2. WiVRn 26.11 reads /etc before the user's dashboard
  # file. Passing -f instead would skip both and make dashboard saves fail.
  environment.etc."wivrn/config.json" = lib.mkIf
    (config.services.wivrn.enable && config.myOS.gpu == "nvidia"
      && !config.services.wivrn.config.enable) {
      text = lib.mkDefault (builtins.toJSON {
        encoder = { encoder = "nvenc"; codec = "h265"; };
      });
    };

  # Keep the group available for Gamescope even without GameMode.
  users.groups.gamemode = lib.mkIf config.programs.gamescope.capSysNice { };
  security.wrappers = {
    gamescope = lib.mkIf (config.programs.gamescope.enable && config.programs.gamescope.capSysNice)
      schedulerWrapper;
    gamemoded = lib.mkIf (config.programs.gamemode.enable && config.programs.gamemode.enableRenice)
      schedulerWrapper;
  };

  environment.systemPackages = with pkgs; [
    comma
    curl
    git
    vim
    wget
    pciutils
    usbutils
    cryptsetup
    sbctl
    tpm2-tools
    age
    inputs.agenix.packages.${system}.default
    bubblewrap
    flatpak
  ];

  specialisation = {
    daily.configuration = {
      imports = [ inputs.hardening.nixosModules.profile-daily ];
    };
  };
}
