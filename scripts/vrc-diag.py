"""Run from the repo as your gaming user. Local output only. Run without sudo."""
import argparse, csv, hashlib, json, math, os, re, shlex, shutil, subprocess, time
from pathlib import Path as P
import datetime, tempfile, threading
from frametimes import summarize

H=P.home()
APP="438100"
def read(p,n=16000000):
    try:
        p=P(p)
        if not p.is_file(): return ""
        with p.open("rb") as f: return f.read(n).decode(errors="replace").strip()
    except OSError: return ""

def cmd(*args,timeout=10):
    try:
        r=subprocess.run(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                         timeout=timeout,env=dict(os.environ,LC_ALL="C"),text=True,errors="replace")
        return r.stdout.strip() if r.returncode==0 else ""
    except (OSError,subprocess.TimeoutExpired): return ""

def number(s):
    try:
        n=float(s)
        return int(n) if n.is_integer() else n if math.isfinite(n) else None
    except (ValueError,TypeError): return None

def version(s):
    return s if re.fullmatch(r'[\w.+() :/_-]{1,100}',s) and '/' not in s and not re.search(r'\d{15}',s) else None

def vdf(p):
    # Only extract selected fields. Never export a VDF, Steam user ID or library path.
    tokens=iter(re.findall(r'"(?:\\.|[^"\\])*"|[{}]',read(p)))
    def obj(level=0):
        if level>64: raise ValueError()
        d={}
        for key in tokens:
            if key=='}': break
            val=next(tokens)
            d[key[1:-1].lower()]=obj(level+1) if val=='{' else val[1:-1].replace(r'\\','\\').replace(r'\"','"')
        return d
    try: return obj()
    except (ValueError,StopIteration): return {}

def find(d,key):
    if isinstance(d,dict):
        for k,v in d.items():
            if k==key: yield v
            elif isinstance(v,dict): yield from find(v,key)

ENV='''PROTON_USE_NTSYNC PROTON_NO_NTSYNC PROTON_NO_ESYNC PROTON_NO_FSYNC PROTON_USE_WINED3D
PROTON_ENABLE_WAYLAND PROTON_ENABLE_HDR PROTON_LOG DXVK_FRAME_RATE DXVK_ASYNC VKD3D_FRAME_RATE
MANGOHUD ENABLE_GAMESCOPE_WSI PRESSURE_VESSEL_IMPORT_OPENXR_1_RUNTIMES __GL_THREADED_OPTIMIZATIONS
__GL_SYNC_TO_VBLANK __GL_SHADER_DISK_CACHE __GL_SHADER_DISK_CACHE_SIZE WINE_FULLSCREEN_FSR
PROTON_ENABLE_NVAPI PROTON_DISABLE_NVAPI WINEESYNC WINEFSYNC WINENTSYNC'''.split()
PRESENCE='''DXVK_CONFIG DXVK_CONFIG_FILE DXVK_HUD VKD3D_CONFIG VK_ICD_FILENAMES VK_DRIVER_FILES
LD_PRELOAD MANGOHUD_CONFIG PRESSURE_VESSEL_FILESYSTEMS_RW XR_RUNTIME_JSON VR_OVERRIDE
WINEDLLOVERRIDES WINEDEBUG STEAM_COMPAT_TOOL_PATHS'''.split()
def env_view(d):
    return {k:(v if k in ENV and re.fullmatch(r'(?i:true|false|on|off|yes|no|-?\d{1,12}(\.\d+)?)',v) else 'set')
            for k,v in d.items() if k in ENV+PRESENCE}
def flags(words):
    out={'env':env_view(dict(w.split('=',1) for w in words if '=' in w)),'flags':[]}
    unknown=0
    it=iter(words)
    for w in it:
        if w in ('gamemoderun','mangohud','gamescope','--no-vr','--enable-debug-gui','--no-steam',
                 '-force-d3d11','-force-d3d12','-force-vulkan','-popupwindow','-f','-b','--fullscreen','--'):
            out['flags'].append(w)
        elif w in ('-w','-h','-W','-H','-r','-F','-screen-width','-screen-height','-screen-fullscreen','--fps'):
            v=next(it,'')
            out[w]=v if re.fullmatch(r'\d{1,5}|fsr|nis|linear|nearest',v) else 'omitted'
        elif re.fullmatch(r'--(?:fps|main-thread-priority|affinity)=[0-9a-fA-Fx-]{1,12}',w):out['flags'].append(w)
        elif w not in ('%command%','env') and w.partition('=')[0] not in ENV+PRESENCE: unknown+=1
    out['other_tokens_omitted']=unknown
    return out

def prefix_tools(folder):
    # Proton records paths used on the last prefix setup. Only return the tool basename.
    text=read(folder/'config_info',64000)
    tools=set()
    for line in text.splitlines():
        m=re.search(r'(?i)/([^/]*proton[^/]*)/(?:files|dist)/(?:share|lib|lib64)(?:/|$)',line)
        if m and version(m[1]):tools.add(m[1])
    return sorted(tools)

def steam():
    roots=[H/'.local/share/Steam',H/'.steam/steam',H/'.steam/root',H/'.steam/debian-installation',
           H/'.var/app/com.valvesoftware.Steam/.local/share/Steam',H/'.var/app/com.valvesoftware.Steam/.steam/steam']
    if os.getenv("XDG_DATA_HOME"):roots.append(P(os.environ['XDG_DATA_HOME'])/'Steam')
    seen=set();result=[]
    for root in roots:
        if not root.is_dir() or root.resolve() in seen: continue
        seen.add(root.resolve())
        info={'flatpak':'.var/app/' in str(root.resolve()),'installs':[],'tool_mappings':[],'launch_options':[]}
        result.append(info)
        folders=vdf(root/'steamapps/libraryfolders.vdf').get('libraryfolders',{})
        libs=[root]+[P(v['path']) for v in folders.values() if isinstance(v,dict) and 'path' in v]
        info['library_count']=len({p.resolve() for p in libs})
        for lib in sorted({p.resolve() for p in libs}):
            a=lib/'steamapps'
            for f in a.glob('appmanifest_*.acf'):
                data=vdf(f).get('appstate',{})
                name=data.get('name','')
                if data.get('appid') not in (APP,'250820') and not re.match(r'^(Proton |Steam Linux Runtime)',name):continue
                rec={'name':version(name),'build':number(data.get('buildid')),'last_updated':number(data.get('lastupdated'))}
                if data.get('appid')==APP:
                    rec['prefix_format']=version(read(a/'compatdata'/APP/'version',100))
                    rec['last_prefix_tools']=prefix_tools(a/'compatdata'/APP)
                    rec['shadercache_exists']=(a/'shadercache'/APP).is_dir()
                    rec['filesystem']=version(cmd('findmnt','-n','-o','FSTYPE','-T',str(a)))
                    try: rec['free_GiB']=round(shutil.disk_usage(a).free/2**30,1)
                    except OSError: pass
                info['installs'].append(rec)
        info['custom_proton']=[version(p.name) for p in (root/'compatibilitytools.d').glob('*') if 'proton' in p.name.lower()]
        for p in [root/'config/config.vdf',*sorted(root.glob('userdata/*/config/localconfig.vdf'),key=lambda x:x.stat().st_mtime,reverse=True)]:
            data=vdf(p)
            for m in find(data,'compattoolmapping'):
                if isinstance(m,dict):
                    for key in (APP,'0'):
                        if isinstance(m.get(key),dict):info['tool_mappings'].append([key,version(m[key].get('name',''))])
            for app in find(data,APP):
                if isinstance(app,dict) and 'launchoptions' in app:
                    try:info['launch_options'].append(flags(shlex.split(app['launchoptions'])))
                    except ValueError:info['launch_options'].append('unparsed')
        for f in (root/'package').glob('steam_client_linux*.manifest'):
            match=re.search(r'"version"\s*"(\d+)"',read(f))
            if match:info['client_manifest']=match[1]
    return result

def processes():
    result=[];pids=[];seen=set()
    watched='steam steamwebhelper gamescope kwin_wayland Hyprland Xwayland wivrn-server vrserver vrcompositor vrmonitor monado-service wayvr gamemoded wineserver pressure-vessel obs Discord vesktop'.lower().split()
    for p in P('/proc').glob('[0-9]*'):
        try:
            if p.stat().st_uid!=os.getuid():continue
        except OSError:continue
        name=read(p/'comm').lower()
        if name in watched:seen.add(name)
        if 'vrchat' not in name and name not in ('wine64-preloade','wine-preloader','wine64','wine'): continue
        args=read(p/'cmdline').split('\0')
        if name!='vrchat.exe' and not any(re.search(r'(?i)(^|[\\/])vrchat\.exe$',s) for s in args): continue
        pids.append(p)
        env=dict(x.split('=',1) for x in read(p/'environ').split('\0') if '=' in x)
        rec={'env_readable':bool(env),'env':env_view(env),'args':flags(args),'tool_candidates':[]}
        for directory in env.get('STEAM_COMPAT_TOOL_PATHS','').split(':'):
            if not directory.startswith('/'):continue
            base=P(directory)
            if 'proton' in base.name.lower():
                rec['tool_candidates'].append([version(base.name),version(read(base/'version',100))])
        maps=read(p/'maps')
        rec['mapped']=sorted(set(re.findall(r'(?i)/(d3d11\.dll|d3d12\.dll|dxgi\.dll|winevulkan\.dll|openvr_api\.dll|openxr_loader\.dll|libvulkan\.so|libnvidia-glcore\.so|libgamemodeauto\.so|libMangoHud\.so)',maps)))
        rec['proton_paths']=sorted({version(x) for x in re.findall(r'(?i)/([^/\n]*proton[^/\n]{0,55})/(?:files|dist)/',maps) if version(x)})
        rec['ntsync_fd_observed']=False
        try:
            for fd in (p/'fd').iterdir():
                try:
                    if os.readlink(fd)=='/dev/ntsync':rec['ntsync_fd_observed']=True;break
                except OSError:pass
        except OSError:rec['ntsync_fd_observed']=None
        rec['limits']=[line for line in read(p/'limits').splitlines() if line.startswith(('Max locked memory','Max realtime priority','Max nice priority','Max open files'))]
        result.append(rec)
    return {'running':sorted(seen),'vrchat':result},pids

def repository():
    r={'head':cmd('git','rev-parse','HEAD'),'tracked_changes':len(cmd('git','diff','--name-only','HEAD').splitlines()),'flakes':{}}
    for label,base in [('repo',P.cwd()),('etc',P('/etc/nixos')),('split',P('templates/default')),('single',P('templates/workstation'))]:
        if not (base/'flake.nix').is_file():continue
        raw=read(base/'flake.lock')
        f=r['flakes'][label]={'locked':bool(raw),'pins':{}}
        if not raw:continue
        f['digest']=hashlib.sha256(raw.encode()).hexdigest()
        try:
            nodes=json.loads(raw)['nodes']
            for k,v in nodes.items():
                if re.fullmatch(r'(?:nixpkgs(?:-unstable)?|hardening|home-manager|lanzaboote|stylix|agenix|impermanence)(?:_\d+)?',k):
                    rev=v.get('locked',{}).get('rev','')
                    f['pins'][k]=rev if re.fullmatch('[0-9a-f]{40,64}',rev) else 'no revision'
        except (TypeError,ValueError,KeyError):f['parse_failed']=True
    return r

def system():
    info={'kernel':os.uname().release,'nixos':version(cmd('nixos-version')),'nix':version(cmd('nix','--version')),
          'session':[version(os.getenv(k,'')) for k in ('XDG_SESSION_TYPE','XDG_CURRENT_DESKTOP')],
          'session_env':env_view(os.environ)}
    for name in ['current-system','booted-system']:
        p=P('/run')/name
        if p.is_symlink():info[name]=p.resolve().name.partition('-')[0]
    packages=cmd('nix-store','-qR','/run/current-system',timeout=35)
    info['closure_candidates']=sorted(set(m[1] for line in packages.splitlines() if (m:=re.match(
        r'^/nix/store/[a-z0-9]+-((?:linux|nvidia-x11|nvidia-settings|libglvnd|vulkan-loader|mesa|kwin|plasma-workspace|xwayland|gamemode|gamescope|mangohud|wivrn|monado|steam|steam-unwrapped|xrizer|wayvr|pipewire|wireplumber|systemd)-[0-9][\w.+-]*)$',line,re.I))))
    info['cpu']=[x for x in cmd('lscpu').splitlines() if x.split(':')[0].strip() in ('Architecture','Model name','CPU(s)','Thread(s) per core','Core(s) per socket','Socket(s)','L3 cache')]
    info['governors']=sorted(set(read(p) for p in P('/sys/devices/system/cpu').glob('cpu*/cpufreq/scaling_governor')))
    info['graphics']=[s for s in cmd('lspci','-nnk').splitlines() if re.search(r'VGA compatible controller|3D controller|Display controller',s)]
    info['vulkan']=[s.strip() for s in cmd('vulkaninfo','--summary',timeout=20).splitlines() if s.strip().partition(' ')[0].strip('\t') in ('deviceName','apiVersion','driverName','driverInfo','driverVersion') or re.match(r'\s*(deviceName|apiVersion|driverName|driverInfo|driverVersion)\s*=',s)]
    info['gpu']=cmd('nvidia-smi','--query-gpu=name,driver_version,memory.total,pcie.link.gen.max,pcie.link.width.max','--format=csv')
    info['monitors']=[s.strip() for s in cmd('kscreen-doctor','-o').splitlines() if s.strip().startswith(('Modes:','Scale:','Vrr:','HDR:'))]
    info['sysctl']={k:number(read('/proc/sys/'+k.replace('.','/'),4096) or cmd('sysctl','-n',k)) for k in '''kernel.sched_rt_period_us kernel.sched_rt_runtime_us kernel.sched_cfs_bandwidth_slice_us kernel.split_lock_mitigate kernel.io_uring_disabled kernel.yama.ptrace_scope kernel.unprivileged_bpf_disabled kernel.kptr_restrict kernel.dmesg_restrict kernel.perf_event_paranoid vm.swappiness vm.max_map_count vm.page-cluster vm.watermark_scale_factor vm.watermark_boost_factor user.max_user_namespaces'''.split()}
    info['boot_flags']=[s for s in read('/proc/cmdline').split() if s.partition('=')[0] in '''pti init_on_alloc init_on_free slub_debug slab_nomerge page_poison page_alloc.shuffle nosmt mitigations debugfs usbcore.authorized_default nvidia_drm.modeset nvidia.NVreg_EnableGpuFirmware amd_pstate iommu split_lock_detect preempt transparent_hugepage'''.split()]
    info['sysfs']={k:read('/sys/'+k) for k in ('devices/system/cpu/smt/active','devices/system/cpu/cpu0/cpufreq/scaling_driver','devices/system/cpu/amd_pstate/status','kernel/mm/transparent_hugepage/enabled','kernel/security/lsm','module/apparmor/parameters/enabled','block/zram0/comp_algorithm','module/nvidia_drm/parameters/modeset','module/nvidia/version')}
    info['groups']=sorted(set(cmd('id','-nG').split())&set('wheel realtime gamemode audio video render input docker libvirtd'.split()))
    info['ntsync_access']=os.access('/dev/ntsync',os.R_OK|os.W_OK)
    info['swap_type_sizeKiB_priority']=[['zram' if 'zram' in v[0] else v[1],number(v[2]),number(v[4])] for line in read('/proc/swaps').splitlines()[1:] if len(v:=line.split())>=5]
    info['mounts']={k:cmd('findmnt','-n','-o','FSTYPE','-T',str(p)) for k,p in [('root','/'),('home',H),('tmp','/tmp'),('store','/nix/store')]}
    info['services']={}
    for user,units in [(False,['avahi-daemon','firewall','nftables','auditd','mullvad-daemon','systemd-oomd','clamav-deep-scan','clamav-impermanence-scan','aide-daily-check']),(True,['wivrn','gamemoded','pipewire','wireplumber'])]:
        for u in units:
            info['services'][u]=cmd('systemctl',*(['--user'] if user else []),'show','-p','LoadState,ActiveState','--value',u+'.service',timeout=2).splitlines()
    info['lan_interface_exists']=P('/sys/class/net/enp5s0').exists()
    info['scanner_timers']={u:cmd('systemctl','is-active',u+'.timer') or None
                            for u in ['clamav-deep-scan','clamav-impermanence-scan','aide-daily-check']}
    info['wivrn_unit']=cmd('systemctl','--user','show','wivrn.service','-p',
                          'LimitMEMLOCK,LimitMEMLOCKSoft,LimitRTPRIO,LimitRTPRIOSoft,Nice').splitlines()
    info['avahi']=[s for s in read('/etc/avahi/avahi-daemon.conf').splitlines() if s.startswith(('use-ipv6=','disable-publishing=','disable-user-service-publishing='))]
    info['ports_observed']={p:bool(re.search(':'+p+r'\s',cmd('ss','-Hlnut'))) if shutil.which('ss') else None for p in ['5353','9757']}
    info['openxr']=[]
    for p in [H/'.config/openxr/1/active_runtime.json',P('/etc/xdg/openxr/1/active_runtime.json'),H/'.config/openvr/openvrpaths.vrpath',H/'.config/wivrn/config.json']:
        if p.is_file():info['openxr'].append([p.name,[k for k in ['steamvr','wivrn','opencomposite','xrizer','monado','nvenc','vaapi','h264','h265','av1'] if k in (str(p.resolve())+read(p)).lower()]])
    return info

def sample(pids):
    d={}
    for line in read('/proc/meminfo').splitlines():
        k,_,v=line.partition(':')
        if k in ['MemTotal','MemAvailable','Cached','SwapFree','SwapTotal','Dirty','Shmem']:d[k+'_KiB']=number(v.split()[0])
    for line in read('/proc/vmstat').splitlines():
        if line.split()[0] in ('pgmajfault','pswpin','pswpout','oom_kill','pgscan_direct','pgscan_kswapd','pgsteal_direct','compact_stall','compact_fail','allocstall_normal','workingset_refault_file'):d[line.split()[0]]=number(line.split()[1])
    for res in ('memory','cpu','io'):
        for line in read('/proc/pressure/'+res).splitlines():
            d[res+'_'+line.split()[0]+'_us']=number(line.split('total=')[-1])
    stat=read('/proc/stat').splitlines()
    d['cpu_ticks']=[number(x) for x in stat[0].split()[1:9]] if stat else None
    d['per_cpu_total_idle_ticks']=[]
    for row in stat:
        if re.match(r'^cpu[0-9]+ ',row):
            ticks=list(map(int,row.split()[1:9]))
            d['per_cpu_total_idle_ticks'].append([sum(ticks),ticks[3]+ticks[4]])
    d['game']=[]
    for p in pids:
        parts=read(p/'stat').rpartition(') ')[2].split()
        if len(parts)<22:continue
        g={k:number(parts[i]) for i,k in [(9,'majfault'),(11,'utime'),(12,'stime'),(16,'nice'),(17,'threads'),(21,'rss_pages')]}
        cg=read(p/'cgroup').partition('0::')[2]
        if cg.startswith('/') and '..' not in P(cg).parts:
            base=P('/sys/fs/cgroup')/cg.lstrip('/')
            g['cpu_throttle']={line.split()[0]:number(line.split()[1]) for line in read(base/'cpu.stat').splitlines() if line.startswith(('nr_throttled ','throttled_usec '))}
        g['sched_ns_runs']=[number(x) for x in read(p/'schedstat').split()]
        d['game'].append(g)
    return d

CFG=P(os.environ.get("XDG_CONFIG_HOME") or H/".config")
APPS="vrchat.exe wivrn-server wayvr steamwebhelper steam kwin_wayland plasmashell xwayland firefox discord vrcx anki electron spectacle gamescope gamemoded pipewire wineserver clamscan aide chromium".split()

def label(p):
    # Only export known labels, never arbitrary executable names or argv.
    comm=read(p/'comm',128).lower().lstrip('.')
    for key in APPS:
        if comm==key or comm.startswith(key+'-') or comm.startswith(key+'_'):
            if key!='electron':return key
    if comm.startswith('electron'):
        if b'/vrcx' in os.fsencode(read(p/'cmdline',4096).lower()):return 'vrcx'
        return 'electron'
    return 'other'

def family(pid):
    result=[]
    for _ in range(7):
        p=P('/proc')/str(pid)
        try:
            if pid<=1 or p.stat().st_uid!=os.getuid():break
        except OSError:break
        result.append(label(p))
        match=re.search(r'^PPid:\s+(\d+)',read(p/'status'),re.M)
        if not match:break
        pid=int(match[1])
    return result

def gpu_clients():
    rows=[]
    fb=None
    for line in cmd('nvidia-smi','pmon','-s','um','-c','1',timeout=5).splitlines():
        a=line.split()
        if 'pid' in a and 'fb' in a:
            fb=a.index('fb')-1
            continue
        if len(a)>2 and a[0].isdigit() and a[1].isdigit():
            rows.append(dict(gpu=int(a[0]),family=family(int(a[1])),
                             fb_MiB=number(a[fb]) if fb is not None and fb<len(a) else None))
    return rows or None

def live():
    apps={}
    for p in P('/proc').glob('[0-9]*'):
        try:
            if p.stat().st_uid!=os.getuid():continue
        except OSError:continue
        k=label(p)
        if k=='other':continue
        rec=apps.setdefault(k,dict(count=0,rss_KiB=0,locked_KiB=0,cpu_ticks=0))
        rec['count']+=1
        fields=read(p/'stat').rpartition(') ')[2].split()
        if len(fields)>12:rec['cpu_ticks']+=int(fields[11])+int(fields[12])
        for field,val in re.findall(r'^(VmLck|VmRSS):\s+(\d+)',read(p/'status'),re.M):
            rec['locked_KiB' if field=='VmLck' else 'rss_KiB']+=int(val)
        if k in ('wivrn-server','wayvr','vrchat.exe','kwin_wayland','pipewire'):
            rec.setdefault('limits',[]).append([s for s in read(p/'limits').splitlines()
                if s.startswith(('Max locked memory','Max realtime priority','Max nice priority'))])
            threads=rec.setdefault('thread_policy_rtprio',{})
            for task in (p/'task').glob('*'):
                t=read(task/'stat').rpartition(') ')[2].split()
                if len(t)>38:
                    pair=t[38]+'/'+t[37]
                    threads[pair]=threads.get(pair,0)+1
    return apps

def config_view():
    out={}
    for where,path in [('host',P('/etc/wivrn/config.json')),('user',CFG/'wivrn/config.json')]:
        try:
            data=json.loads(path.read_text())
            if 'encoder' not in data:out[where]='no encoder key';continue
            v=data['encoder']
            def clean(t):
                if isinstance(t,str):t={'encoder':t}
                if not isinstance(t,dict):return 'unknown'
                return {key:x if x in ('nvenc','vaapi','vulkan','x264','h264','h265','av1','raw') else 'other'
                        for key,x in t.items() if key in ('encoder','codec')}
            out[where]=[clean(x) for x in v] if isinstance(v,list) else clean(v)
        except FileNotFoundError:out[where]='absent'
        except (OSError,ValueError,TypeError):out[where]='unreadable'
    base=CFG/'wayvr'
    values={}
    layers=[]
    for f in [base/'config.yaml',base/'config.json5',*sorted((base/'conf.d').glob('*'))]:
        if not f.is_file() or f.suffix not in ('.json5','.json','.yaml','.yml'):continue
        keys={k:json.loads(v) for k,v in re.findall(
            r'(?mi)^\s*["\x27]?(screen_render_down|screen_max_height)["\x27]?\s*:\s*(true|false|[1-9][0-9]{0,4})\b',read(f).lower())}
        layers.append({'managed':f.name=='zzz-player-vram.yaml','keys':keys})
        values.update(keys)
    try:
        settings=json.loads((CFG/'discord/settings.json').read_text())
        out['discord_boolean_preferences']={k:settings[k] for k in
            ('enableHardwareAcceleration','hardwareAcceleration','disableHardwareAcceleration','USE_GPU')
            if isinstance(settings,dict) and isinstance(settings.get(k),bool)}
    except (ValueError,OSError):out['discord_boolean_preferences']=None
    out['wayvr_layers']=layers
    out['wayvr_estimate_only']=values
    return out

def swaps():
    result=[]
    for row in read('/proc/swaps').splitlines()[1:]:
        a=row.split()
        if len(a)<5:continue
        z=bool(re.fullmatch('/dev/zram[0-9]+',a[0]))
        item=dict(type='zram' if z else a[1],used_KiB=number(a[3]),priority=number(a[4]))
        if z:
            path=P('/sys/block')/P(a[0]).name
            stat=read(path/'stat').split()
            if len(stat)>6:item.update(read_sectors=int(stat[2]),written_sectors=int(stat[6]))
            item['original_compressed_allocated_bytes']=[number(x) for x in read(path/'mm_stat').split()[:3]]
        result.append(item)
    return result or None

EVENTS={
 'nvkms_fallback':'Failed to allocate NVKMS video memory',
 'gem_failure':'Failed to allocate NVKMS memory for GEM object',
 'vulkan_oom':'VK_ERROR_OUT_OF_(DEVICE|HOST)_MEMORY|out of device memory',
 'xr_vulkan':'XRT_ERROR_VULKAN','swapchain':'(fail|error).*swapchain|swapchain.*(fail|error)',
 'xid':'NVRM: Xid','system_oom':'out of memory:|oom-kill|killed process|systemd-oomd.*killed',
 'allocation':'page allocation failure','rt_throttled':'RT throttling','lockup':'soft lockup|hard lockup|blocked for more than',
 'denial':'apparmor=.*DENIED|avc:.*denied','split_lock':'split.lock',
 'spectacle':'spectacle','kwin':'kwin_wayland','wivrn':'wivrn','wayvr':'wayvr',
 'crash':'segfault|dumped core|core dumped','audio':'xrun|underrun',
 'gpu_fault':'fallen off the bus|gpu has fallen|GPU fault|Flip event timeout',
 'encoder_nvenc_hevc':r'nvenc\s*\(h265','encoder_x264':r'x264\s*\(h264',
 'scanner':'clamav-(deep|impermanence)-scan|aide-daily-check'}
def journal(start,end,system,previous=False):
    exe='/run/current-system/sw/bin/journalctl' if system else shutil.which('journalctl')
    if not exe:return {'status':'unavailable'}
    args=(['sudo','-n','--',exe] if system else [exe])+['-b','--since=@'+str(int(start)),
            '--until=@'+str(math.ceil(end)),'--no-pager','-n','10001','-o','short-unix']
    if previous:
        args=(['sudo','-n','--',exe] if system else [exe])+['-b','-1','--no-pager','-n','10001','-o','short-unix']
    try:
        r=subprocess.run(args,capture_output=True,text=True,errors='replace',timeout=18)
        if r.returncode or not r.stdout.strip():return {'status':'unavailable or empty'}
        rows=r.stdout.splitlines()
        if previous:
            timed=[(float(m[1]),line) for line in rows if (m:=re.match(r'^(\d+\.\d+) ',line))]
            if not timed:return {'status':'no previous boot visible'}
            r.stdout='\n'.join(line for t,line in timed if t>=timed[-1][0]-600)
            rows=r.stdout.splitlines()
        stamps=[float(x.group(1)) for line in rows if (x:=re.match(r'^(\d+\.\d+) ',line))]
        if not stamps:return {'status':'no visible entries'}
        return dict(scope='system' if system else 'user-visible only',lines=len(stamps),
                    possibly_truncated=(len(timed) if previous else len(stamps))>10000,first=stamps[0],last=stamps[-1],
                    message_matches={k:len(re.findall(pattern,r.stdout,re.I)) for k,pattern in EVENTS.items()})
    except (OSError,subprocess.TimeoutExpired):return {'status':'unavailable'}

def timestamp(t):
    return datetime.datetime.fromtimestamp(t).astimezone().isoformat(timespec='milliseconds')

def frames(path,hz):
    if not path:return None
    try:
        stats=summarize(P(path).expanduser(),1000/hz if hz else 16.667)
        keys='frames seconds avg_fps low1 low01 p50_ms p99_ms p999_ms max_ms over_budget_percent'.split()
        result=dict(zip(keys,stats))
        if not hz:result.pop('over_budget_percent')
        return result
    except (OSError,ValueError,OverflowError,csv.Error):return 'missing or invalid per-frame CSV'

def capture(label,seconds,info,save,system):
    info['start'],pids=processes()
    if label not in ('idle','apps') and not pids:print('Warning: VRChat not detected.')
    info.update(config=config_view(),gpu_clients_before=gpu_clients(),apps_before=live(),
                page_bytes=os.sysconf('SC_PAGE_SIZE'),ticks_per_sec=os.sysconf('SC_CLK_TCK'))
    fields='index,memory.used,memory.free,memory.reserved,memory.total,utilization.gpu,utilization.memory,utilization.encoder,temperature.gpu,clocks.current.graphics,clocks.current.memory,pstate,power.draw,pcie.link.gen.current,pcie.link.width.current'
    if not cmd('nvidia-smi','--query-gpu='+fields,'--format=csv,noheader,nounits',timeout=4):
        fields=fields.replace('memory.reserved,','').replace('utilization.encoder,','')
    info.update(gpu_fields=fields,gpu_rows=[],dmon_fields='gpu,PCIe_RX_MBps,PCIe_TX_MBps',dmon=[],samples=[])
    jobs=[]
    def collect(stream,rows,kind):
        for line in stream:
            t=round(time.monotonic()-start,3)
            if kind=='gpu_rows':
                a=[x.strip() for x in line.split(',')]
                if len(a)==len(fields.split(',')):
                    rows.append([t]+[x if re.fullmatch(r'P\d+',x) else number(x) for x in a])
            elif re.fullmatch(r'\s*\d+\s+[\d.-]+\s+[\d.-]+\s*',line):
                rows.append([t]+[number(x) for x in line.split()])
    info['gpu_fields']='t_s,'+fields
    info['dmon_fields']='t_s,'+info['dmon_fields']
    begin=time.time()
    start=time.monotonic()
    info.update(start_time=timestamp(begin),complete=False)
    print('CAPTURE START',label,seconds,'seconds',flush=True)
    try:
        for kind,args in [('gpu_rows',['--query-gpu='+fields,'--format=csv,noheader,nounits','-l','1']),
                          ('dmon',['dmon','-s','t','-d','1'])]:
            try:
                job=subprocess.Popen(['nvidia-smi',*args],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                                     env=dict(os.environ,LC_ALL='C'),text=True,errors='replace')
            except OSError:continue
            reader=threading.Thread(target=collect,args=(job.stdout,info[kind],kind),daemon=True)
            reader.start()
            jobs.append((job,reader))
        for i in range(seconds+1):
            time.sleep(max(0,start+i-time.monotonic()))
            row=dict(t=round(time.monotonic()-start,3),**sample(pids),swap=swaps())
            if i%15==0:
                row['apps']=live()
                row['scanner_processes_visible']=sum(read(p,64) in ('clamscan','aide','freshclam')
                                                     for p in P('/proc').glob('[0-9]*/comm'))
            info['samples'].append(row)
            if i%10==0:save()
        info['complete']=True
    finally:
        end=time.time()
        info['end_time']=timestamp(end)
        for job,reader in jobs:
            job.terminate()
            try:job.wait(timeout=2)
            except subprocess.TimeoutExpired:job.kill();job.wait()
            reader.join(timeout=2)
            job.stdout.close()
        save()
    print('CAPTURE END. Stop any frame logging now.',flush=True)
    info['gpu_clients_after']=gpu_clients()
    info['end']=processes()[0]
    info['config_after']=config_view()
    info['journal']=journal(begin,end,system)
    if label in ('headset','desktop'):
        info['pre_capture_journal_5min']=journal(begin-300,begin,system)
        info['steam_after_launch']=steam()
    if system and 'message_matches' not in info['journal']:
        info['unprivileged_fallback']=journal(begin,end,False)
    save()
    print('GPU samples:',len(info['gpu_rows']),'Journal:',info['journal'].get('scope','unavailable'))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=['all','idle','apps','desktop','headset'],default='all')
    parser.add_argument('--seconds',type=int,default=180)
    parser.add_argument('--system-journal',action='store_true',help='Use cached sudo only for bounded journalctl reads')
    parser.add_argument('--previous-boot',action='store_true',help='Summarize last 10 minutes of the previous journal')
    args=parser.parse_args()
    if os.getuid()==0:parser.error('Run as player, never with sudo')
    if not 5<=args.seconds<=600:parser.error('Use 5 to 600 seconds')
    os.umask(0o077)
    base=H/'VRChat-Diagnostics'
    base.mkdir(mode=0o700,exist_ok=True)
    folder=P(tempfile.mkdtemp(prefix=time.strftime('%Y%m%d-%H%M%S-'),dir=base))
    path=folder/'report.json'
    if not args.previous_boot:
        (folder/'boot-id.local').write_text(read('/proc/sys/kernel/random/boot_id'))
    report=dict(errors=[],captures=[],created=timestamp(time.time()))
    def save():
        tmp=folder/'partial'
        with tmp.open('w') as f:
            json.dump(report,f,allow_nan=False,separators=(',',':'))
            f.flush()
            os.fsync(f.fileno())
        tmp.replace(path)
    print('Private report:',path,flush=True)
    save()
    if args.previous_boot and args.system_journal:
        try:subprocess.run(['sudo','-v'],timeout=60)
        except (OSError,subprocess.TimeoutExpired):pass
    if args.previous_boot:
        report['previous_boot']=journal(0,0,args.system_journal,previous=True)
        save()
        print(report['previous_boot'])
        return
    for key,fn in [('repo',repository),('host',system),('steam',steam)]:
        print('Collecting',key,flush=True)
        try:report[key]=fn()
        except Exception as e:report['errors'].append([key,type(e).__name__])
        save()
    report['wrappers']={}
    for key in ('gamemoded','gamescope'):
        try:
            import grp
            s=(P('/run/wrappers/bin')/key).stat()
            report['wrappers'][key]=[oct(s.st_mode&0o7777),s.st_uid==0,grp.getgrgid(s.st_gid).gr_name=='gamemode']
        except (OSError,KeyError):report['wrappers'][key]=None
    stages={'idle':'Steam only, VRChat closed, Quest disconnected',
            'apps':'Add Firefox, Discord, VRCX and Anki. Leave VRChat closed',
            'desktop':'Same apps plus desktop VRChat. Quest disconnected, WayVR closed',
            'headset':'Restart VRChat in VR with Quest 2, WiVRn and WayVR open. Keep the apps'}
    for mode in (stages if args.mode=='all' else [args.mode]):
        seconds=min(args.seconds,45) if mode in ('idle','apps') else args.seconds
        print('\n',mode,'—',stages[mode],flush=True)
        a=input('Ready? Enter to start, s skip, q finish: ').lower().strip()
        if a=='s':continue
        if a=='q':break
        r={'mode_user_label':mode,'reported':{}}
        report['captures'].append(r)
        if args.system_journal:
            print('Optional journal authorization. Only journalctl runs as root.',flush=True)
            try:subprocess.run(['sudo','-v'],timeout=60)
            except (OSError,subprocess.TimeoutExpired):pass
        print('Switch back now. Sampling begins in about 10 seconds.',flush=True)
        time.sleep(8)
        try:capture(mode,seconds,r,save,args.system_journal)
        except Exception as e:
            print('Capture error:',type(e).__name__)
            report['errors'].append([mode,type(e).__name__])
            save()
            continue
        if mode in ('desktop','headset'):
            for k in ['target_Hz','MSAA_samples_0_for_off','max_shown_avatars']+(
                ['render_width_per_eye','render_height_per_eye','stream_Mbps'] if mode=='headset' else []):
                n=number(input(k+' (Enter if unknown): '))
                r['reported'][k]=n if n is not None and 0<=n<=100000 else None
            csv_path=input('Optional VRChat MangoHud CSV path, Enter to skip: ').strip().strip('"').strip("'")
            r['frames']=frames(csv_path,r['reported']['target_Hz'])
            print('Frame summary:',r['frames'])
        for k in ['discord_ui_acceleration_on','discord_voice_connected','mirror_visible','stale_windows','spectacle_failed','stutter','audio_dropouts']:
            r['reported'][k]={'y':True,'n':False}.get(input(k+' (y/n/Enter unknown): ').strip().lower())
        save()
    print('Share only if desired:',path)

if __name__=='__main__':
    try:main()
    except (EOFError,KeyboardInterrupt):print('Stopped. Earlier checkpoints retained.')
