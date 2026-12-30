# Reference account: player — the daily-desktop persona.
#
# Pure data: declares the user's identity shape via the two-axis
# framework (modules/core/users-framework.nix). The system side is
# wired by modules/core/users.nix reading this attrset.
#
# `allowWheel = true` adds the wheel group automatically; do not list
# it in `extraGroups` directly.
{ config, lib, pkgs, ... }: {
  myOS.users.player = {
    activeOnProfiles = [ "daily" ];
    description = "Daily desktop";
    shell = pkgs.zsh;
    extraGroups = [
      "networkmanager"
      "video"
      "audio"
      "input"
      "render"
    ] ++ lib.optional config.services.wivrn.enable "realtime"
      ++ lib.optional (config.programs.gamemode.enable
        || (config.programs.gamescope.enable && config.programs.gamescope.capSysNice)) "gamemode";
    allowWheel = true;
    home = {
      persistent = true;
      btrfsSubvol = "@home-daily";
    };
    homeManagerConfig = ./home/player.nix;

    # Leave operator-owned identity and audio aliases unset in the
    # reference template so deployments start from a clean slate.
  };
}
