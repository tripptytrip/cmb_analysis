#!/bin/bash
# What a pod's host looks like, asked when its speed gate reads slow: the processor, the share of it the pod may
# use, where it is, what is busy, and whether the pod is being held back.
echo "cpu:       $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | xargs)"
echo "quota:     $(cat /sys/fs/cgroup/cpu.max 2> /dev/null)  nproc $(nproc)  load $(cat /proc/loadavg)"
echo "where:     $(tr '\0' '\n' < /proc/1/environ | grep -E '^RUNPOD_(DC_ID|CPU_COUNT|POD_HOSTNAME)=' | tr '\n' ' ')"
echo "held back: $(grep -E 'nr_periods|nr_throttled|throttled_usec' /sys/fs/cgroup/cpu.stat 2> /dev/null | tr '\n' ' ')"
echo "busy:"
ps -eo pcpu,etime,args --sort=-pcpu | head -6 | cut -c1-120
