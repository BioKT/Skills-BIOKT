# scan_procs.sh — report compute processes on this host (macOS or Linux).
#
# Sourced or piped into bash; reads its settings from environment variables
# so the whole remote scan can be sent as one `ssh <host> 'bash -s'` stdin
# (no regex appears on any process command line, so the scan never matches
# itself).
#
#   PROC_RE      names to report always (extended regex on the command line)
#   PROC_IGNORE  command lines never reported (extended regex)
#   CPU_MIN      %CPU (of one core) above which any process is reported
#   AGE_MIN      ...but only if it has run at least this many minutes
#
# A process is reported if it matches PROC_RE, holds an NVIDIA GPU, or
# uses >= CPU_MIN % for >= AGE_MIN minutes, for ANY user.
# Output, one line per process:
#   ===PROC: <cwd> | <pid> <args> || user=<u> ppid=<p> cpu=<%> age=<min> gpu=<idx>:<MiB>|- via=<name,gpu,cpu>
# and one line per GPU:
#   ===GPU: <idx> util=<%> mem=<used>/<total>MiB

PROC_RE=${PROC_RE:-gmx|mdrun|pmemd|sander|namd|lmp|openmm|calvados|plumed}
PROC_IGNORE=${PROC_IGNORE:-^(-?(ba|z|da|k)?sh|sshd|ssh|awk|grep|ps|top|htop|tmux|screen)( |:|$)}
CPU_MIN=${CPU_MIN:-50}
AGE_MIN=${AGE_MIN:-10}

__gpus=""; __apps=""
if command -v nvidia-smi >/dev/null 2>&1; then
  __gpus=$(nvidia-smi --query-gpu=index,pci.bus_id,utilization.gpu,memory.used,memory.total \
    --format=csv,noheader,nounits 2>/dev/null | tr -d ' ')
  __apps=$(nvidia-smi --query-compute-apps=pid,gpu_bus_id,used_memory \
    --format=csv,noheader,nounits 2>/dev/null | tr -d ' ')
  echo "$__gpus" | awk -F, 'NF>=5{print "===GPU: "$1" util="$3"% mem="$4"/"$5"MiB"}'
fi

if [ "$(uname)" = Darwin ]; then
  __ps=$(ps -Ao pid=,ppid=,user=,pcpu=,etime=,args= 2>/dev/null)
else
  __ps=$(ps -eo pid=,ppid=,user:32=,pcpu=,etime=,args= 2>/dev/null)
fi

echo "$__ps" | awk -v re="$PROC_RE" -v ign="$PROC_IGNORE" \
    -v cm="$CPU_MIN" -v am="$AGE_MIN" -v gl="$__gpus" -v al="$__apps" '
function mins(e,  d,n,t) {            # [[dd-]hh:]mm:ss -> minutes
  d=0; if (index(e,"-")) { split(e,t,"-"); d=t[1]; e=t[2] }
  n=split(e,t,":")
  if (n==3) return d*1440 + t[1]*60 + t[2]
  if (n==2) return d*1440 + t[1]
  return 0
}
BEGIN {
  n=split(gl,a,"\n"); for(i=1;i<=n;i++){ split(a[i],b,","); idx[b[2]]=b[1] }
  n=split(al,a,"\n"); for(i=1;i<=n;i++){ split(a[i],b,",")
    if (b[1]!="") gpu[b[1]]=(b[2] in idx ? idx[b[2]] : "?") ":" b[3] }
}
NF>=6 {
  pid=$1; ppid=$2; user=$3; cpu=$4; age=mins($5)
  args=$0; sub(/^ *[0-9]+ +[0-9]+ +[^ ]+ +[0-9.,]+ +[0-9:-]+ +/,"",args)
  if (args ~ ign) next
  why=""
  if (args ~ re) why="name"
  if (pid in gpu) why=why (why?",":"") "gpu"
  if (cpu+0>=cm && age>=am && user!="root") why=why (why?",":"") "cpu"
  if (why=="") next
  printf "%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n", pid, ppid, user, cpu, age,
         (pid in gpu ? gpu[pid] : "-"), why, args
}' | while IFS="$(printf '\t')" read -r pid ppid user cpu age g why args; do
  if [ -r "/proc/$pid/cwd" ] || [ -d /proc ]; then
    cwd=$(readlink "/proc/$pid/cwd" 2>/dev/null)
  else
    cwd=$(lsof -p "$pid" -a -d cwd -Fn 2>/dev/null | grep '^n' | sed 's/^n//')
  fi
  echo "===PROC: ${cwd:-unknown} | $pid $args || user=$user ppid=$ppid cpu=$cpu age=$age gpu=$g via=$why"
done
