PS C:\WINDOWS\system32> wsl --status
Default Distribution: Ubuntu
Default Version: 2
WSL1 is not supported with your current machine configuration.
Please enable the "Windows Subsystem for Linux" optional component to use WSL1.
PS C:\WINDOWS\system32> wsl --list --verbose
  NAME            STATE           VERSION
* Ubuntu          Running         2
  Ubuntu-24.04    Stopped         2
PS C:\WINDOWS\system32> Get-CimInstance Win32_VideoController |
>>     Select-Object Name, AdapterRAM, DriverVersion

Name                         AdapterRAM DriverVersion
----                         ---------- -------------
AMD Radeon(TM) 860M Graphics  536870912 32.0.22050.4002


PS C:\WINDOWS\system32> Get-CimInstance Win32_Processor |
>>     Select-Object Name, NumberOfCores, NumberOfLogicalProcessors

Name                                            NumberOfCores NumberOfLogicalProcessors
----                                            ------------- -------------------------
AMD Ryzen AI 7 PRO 350 w/ Radeon 860M                       8                        16


PS C:\WINDOWS\system32> Get-CimInstance Win32_ComputerSystem |
>>     Select-Object @{Name="RAM_GB";Expression={[math]::Round($_.TotalPhysicalMemory/1GB,2)}}

RAM_GB
------
 31.28


PS C:\WINDOWS\system32> Get-CimInstance Win32_VideoController |
>>     Select-Object Name, DriverVersion, AdapterRAM

Name                         DriverVersion   AdapterRAM
----                         -------------   ----------
AMD Radeon(TM) 860M Graphics 32.0.22050.4002  536870912


PS C:\WINDOWS\system32> Get-ComputerInfo |
>>     Select-Object WindowsProductName, WindowsVersion, OsBuildNumber

WindowsProductName    WindowsVersion OsBuildNumber
------------------    -------------- -------------
Windows 10 Enterprise 2009           26200


PS C:\WINDOWS\system32>


an20664901@APL-5CG6073TGZ:~/local-ai/mcp-servers$ cat /etc/os-release
PRETTY_NAME="Ubuntu 26.04.1 LTS"
NAME="Ubuntu"
VERSION_ID="26.04"
VERSION="26.04.1 LTS (Resolute Raccoon)"
VERSION_CODENAME=resolute
ID=ubuntu
ID_LIKE=debian
HOME_URL="https://www.ubuntu.com/"
SUPPORT_URL="https://help.ubuntu.com/"
BUG_REPORT_URL="https://bugs.launchpad.net/ubuntu/"
PRIVACY_POLICY_URL="https://www.ubuntu.com/legal/terms-and-policies/privacy-policy"
UBUNTU_CODENAME=resolute
LOGO=ubuntu-logo
an20664901@APL-5CG6073TGZ:~/local-ai/mcp-servers$ uname -a
Linux APL-5CG6073TGZ 6.6.87.2-microsoft-standard-WSL2 #1 SMP PREEMPT_DYNAMIC Thu Jun  5 18:30:46 UTC 2025 x86_64 GNU/Linux
an20664901@APL-5CG6073TGZ:~/local-ai/mcp-servers$ uname -m
x86_64
an20664901@APL-5CG6073TGZ:~/local-ai/mcp-servers$ lscpu
Architecture:             x86_64
  CPU op-mode(s):         32-bit, 64-bit
  Address sizes:          48 bits physical, 48 bits virtual
  Byte Order:             Little Endian
CPU(s):                   16
  On-line CPU(s) list:    0-15
Vendor ID:                AuthenticAMD
  Model name:             AMD Ryzen AI 7 PRO 350 w/ Radeon 860M
    CPU family:           26
    Model:                96
    Thread(s) per core:   2
    Core(s) per socket:   8
    Socket(s):            1
    Stepping:             0
    BogoMIPS:             3992.40
    Flags:                fpu vme de pse tsc msr pae mce cx8 apic sep mtrr pge mca cmov pat pse36 clflush mmx fxsr sse s
                          se2 ht syscall nx mmxext fxsr_opt pdpe1gb rdtscp lm constant_tsc rep_good nopl tsc_reliable no
                          nstop_tsc cpuid extd_apicid tsc_known_freq pni pclmulqdq ssse3 fma cx16 sse4_1 sse4_2 movbe po
                          pcnt aes xsave avx f16c rdrand hypervisor lahf_lm cmp_legacy svm cr8_legacy abm sse4a misalign
                          sse 3dnowprefetch osvw topoext perfctr_core ssbd ibrs ibpb stibp vmmcall fsgsbase bmi1 avx2 sm
                          ep bmi2 erms invpcid avx512f avx512dq rdseed adx smap avx512ifma clflushopt clwb avx512cd sha_
                          ni avx512bw avx512vl xsaveopt xsavec xgetbv1 xsaves avx_vnni avx512_bf16 clzero xsaveerptr ara
                          t npt nrip_save tsc_scale vmcb_clean flushbyasid decodeassists pausefilter pfthreshold v_vmsav
                          e_vmload avx512vbmi umip avx512_vbmi2 gfni vaes vpclmulqdq avx512_vnni avx512_bitalg avx512_vp
                          opcntdq rdpid fsrm avx512_vp2intersect
Virtualization features:
  Virtualization:         AMD-V
  Hypervisor vendor:      Microsoft
  Virtualization type:    full
Caches (sum of all):
  L1d:                    384 KiB (8 instances)
  L1i:                    256 KiB (8 instances)
  L2:                     8 MiB (8 instances)
  L3:                     16 MiB (1 instance)
NUMA:
  NUMA node(s):           1
  NUMA node0 CPU(s):      0-15
Vulnerabilities:
  Gather data sampling:   Not affected
  Itlb multihit:          Not affected
  L1tf:                   Not affected
  Mds:                    Not affected
  Meltdown:               Not affected
  Mmio stale data:        Not affected
  Reg file data sampling: Not affected
  Retbleed:               Not affected
  Spec rstack overflow:   Not affected
  Spec store bypass:      Mitigation; Speculative Store Bypass disabled via prctl
  Spectre v1:             Mitigation; usercopy/swapgs barriers and __user pointer sanitization
  Spectre v2:             Mitigation; Retpolines; IBPB conditional; IBRS_FW; STIBP always-on; RSB filling; PBRSB-eIBRS N
                          ot affected; BHI Not affected
  Srbds:                  Not affected
  Tsx async abort:        Not affected
an20664901@APL-5CG6073TGZ:~/local-ai/mcp-servers$ lscpu | grep -E 'Architecture|CPU\(s\)|Model name|Thread|Core|Socket'
Architecture:                         x86_64
CPU(s):                               16
On-line CPU(s) list:                  0-15
Model name:                           AMD Ryzen AI 7 PRO 350 w/ Radeon 860M
Thread(s) per core:                   2
Core(s) per socket:                   8
Socket(s):                            1
NUMA node0 CPU(s):                    0-15
an20664901@APL-5CG6073TGZ:~/local-ai/mcp-servers$ nproc
16
an20664901@APL-5CG6073TGZ:~/local-ai/mcp-servers$ free -h
               total        used        free      shared  buff/cache   available
Mem:            15Gi       1.4Gi        13Gi       3.7Mi       645Mi        13Gi
Swap:          4.0Gi          0B       4.0Gi
an20664901@APL-5CG6073TGZ:~/local-ai/mcp-servers$ grep -E 'MemTotal|MemAvailable|SwapTotal|SwapFree' /proc/meminfo
MemTotal:       16001216 kB
MemAvailable:   14560868 kB
SwapTotal:       4194304 kB
SwapFree:        4194304 kB
an20664901@APL-5CG6073TGZ:~/local-ai/mcp-servers$ df -h /
Filesystem      Size  Used Avail Use% Mounted on
/dev/sdd       1007G   23G  934G   3% /
an20664901@APL-5CG6073TGZ:~/local-ai/mcp-servers$ df -h ~
Filesystem      Size  Used Avail Use% Mounted on
/dev/sdd       1007G   23G  934G   3% /
an20664901@APL-5CG6073TGZ:~/local-ai/mcp-servers$ ls -l /dev/dxg
crw-rw-rw- 1 root root 10, 125 Nov  9 10:18 /dev/dxg
an20664901@APL-5CG6073TGZ:~/local-ai/mcp-servers$ ls -l /dev/dri 2>/dev/null
an20664901@APL-5CG6073TGZ:~/local-ai/mcp-servers$ echo "===== OS ====="
cat /etc/os-release

echo
echo "===== KERNEL ====="
uname -a

echo
echo "===== CPU ====="
lscpu | grep -E 'Architecture|CPU\(s\)|Model name|Thread|Core|Socket'

echo
echo "===== LOGICAL CPUs ====="
nproc

echo
echo "===== MEMORY ====="
free -h

echo
echo "===== DISK ====="
df -h /

echo
echo "===== WSL GPU INTERFACE ====="
ls -l /dev/dxg 2>/dev/null || echo "/dev/dxg not found"

echo
echo "===== DRI ====="
ls -l /dev/dri 2>/dev/null || echo "/dev/dri not found"
===== OS =====
PRETTY_NAME="Ubuntu 26.04.1 LTS"
NAME="Ubuntu"
VERSION_ID="26.04"
VERSION="26.04.1 LTS (Resolute Raccoon)"
VERSION_CODENAME=resolute
ID=ubuntu
ID_LIKE=debian
HOME_URL="https://www.ubuntu.com/"
SUPPORT_URL="https://help.ubuntu.com/"
BUG_REPORT_URL="https://bugs.launchpad.net/ubuntu/"
PRIVACY_POLICY_URL="https://www.ubuntu.com/legal/terms-and-policies/privacy-policy"
UBUNTU_CODENAME=resolute
LOGO=ubuntu-logo

===== KERNEL =====
Linux APL-5CG6073TGZ 6.6.87.2-microsoft-standard-WSL2 #1 SMP PREEMPT_DYNAMIC Thu Jun  5 18:30:46 UTC 2025 x86_64 GNU/Linux

===== CPU =====
Architecture:                         x86_64
CPU(s):                               16
On-line CPU(s) list:                  0-15
Model name:                           AMD Ryzen AI 7 PRO 350 w/ Radeon 860M
Thread(s) per core:                   2
Core(s) per socket:                   8
Socket(s):                            1
NUMA node0 CPU(s):                    0-15

===== LOGICAL CPUs =====
16

===== MEMORY =====
               total        used        free      shared  buff/cache   available
Mem:            15Gi       1.4Gi        13Gi       3.7Mi       646Mi        13Gi
Swap:          4.0Gi          0B       4.0Gi

===== DISK =====
Filesystem      Size  Used Avail Use% Mounted on
/dev/sdd       1007G   23G  934G   3% /

===== WSL GPU INTERFACE =====
crw-rw-rw- 1 root root 10, 125 Nov  9 10:18 /dev/dxg

===== DRI =====
/dev/dri not found
an20664901@APL-5CG6073TGZ:~/local-ai/mcp-servers$