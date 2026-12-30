#!/usr/bin/env bash
# Runtime: WiVRn VR layer.
# Template-agnostic: checks myOS.gaming.vr.enable instead of profile.
source "${BASH_SOURCE%/*}/../lib/common.sh"

# Check if VR feature is enabled
vr_enabled=$(config_value "myOS.gaming.vr.enable" | jq_cmd -r 'select(type=="boolean")')
if [[ "$vr_enabled" != "true" ]]; then
  skip "myOS.gaming.vr.enable != true - VR not configured"
  exit 0
fi

describe "wivrn service declared + state"
# services.wivrn enables a user unit; it may be inactive until a VR client
# connects. Accept active OR loaded-but-inactive as long as the unit exists.
if systemctl --user cat wivrn.service >/dev/null 2>&1; then
  pass "wivrn.service unit is defined (user scope)"
  state=$(systemctl --user is-active wivrn.service 2>&1 || true)
  case "$state" in
    active) pass "wivrn.service active" ;;
    inactive) info "wivrn.service idle, retry while streaming" ;;
    failed) fail "wivrn.service failed" ;;
    *) info "wivrn.service state: $state" ;;
  esac
else
  fail "wivrn.service unit missing"
fi

describe "WiVRn unit and running server limits"
# The user manager can impose a lower ceiling than the requested unit values.
if limits=$(systemctl --user show wivrn.service -p LimitRTPRIO -p LimitMEMLOCK -p MainPID); then
  info "$limits"
  pid=$(sed -n 's/^MainPID=//p' <<<"$limits")
  if [[ $pid =~ ^[1-9][0-9]*$ && -r /proc/$pid/limits ]]; then
    if observed=$(LC_ALL=C grep -E '^Max (locked memory|realtime priority)' "/proc/$pid/limits"); then
      info "$observed"
    else
      warn "could not read live WiVRn limits"
    fi
  else
    info "no readable server process limits"
  fi
else
  warn "WiVRn user manager properties unavailable"
fi

# A socket does not establish reachability. Check both filters and a second
# network as described in docs/pipeline/GAMING-AB.md.
if command -v ss >/dev/null && sockets=$(ss -H -lnut 'sport = :9757'); then
  info "${sockets:-no socket on port 9757 at sample time}"
fi

describe "wayvr (overlay) shipped as part of gaming stack"
if command -v wayvr >/dev/null 2>&1 || find /run/current-system/sw -name 'wayvr*' 2>/dev/null | grep -q .; then
  pass "wayvr binary present"
else
  warn "wayvr not found in system environment"
fi
