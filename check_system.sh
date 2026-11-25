#!/bin/bash
# ==============================================================================
# DATALOGGER SYSTEM HEALTH CHECK - Raspberry Pi 3B+
# ==============================================================================

# Mau sac hien thi
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

echo -e "${CYAN}====================================================${NC}"
echo -e "${CYAN}       KIEM TRA TRANG THAI RASPBERRY PI 3B+        ${NC}"
echo -e "${CYAN}====================================================${NC}"
echo "Thoi gian: $(date)"
echo ""

# 1. NHIET DO CPU
echo -e "${YELLOW}1. Nhiet do CPU (Temperature):${NC}"
if command -v vcgencmd &> /dev/null; then
    TEMP=$(vcgencmd measure_temp | egrep -o '[0-9]*\.[0-9]*')
    echo -n "   Nhiet do hien tai: ${TEMP}°C -> "
    TEMP_INT=${TEMP%.*}
    if [ "$TEMP_INT" -lt 65 ]; then
        echo -e "${GREEN}Tot (Mat me)${NC}"
    elif [ "$TEMP_INT" -lt 75 ]; then
        echo -e "${YELLOW}Am (Binh thuong)${NC}"
    elif [ "$TEMP_INT" -lt 80 ]; then
        echo -e "${YELLOW}Kha nong (Can chu y tan nhiet)${NC}"
    else
        echo -e "${RED}Qua nong! (>80°C co the bi giam xung/treo)${NC}"
    fi
else
    # Fallback cho he dieu hanh khong co vcgencmd
    TEMP_RAW=$(cat /sys/class/thermal/thermal_zone0/temp 2>/dev/null)
    if [ -n "$TEMP_RAW" ]; then
        TEMP_C=$(echo "scale=1; $TEMP_RAW / 1000" | bc)
        echo "   Nhiet do CPU: ${TEMP_C}°C"
    fi
fi
echo ""

# 2. KIEM TRA SUT NGUON & GIAM XUNG (THROTTLED STATUS)
echo -e "${YELLOW}2. Tinh trang nguon dien & Giam xung (Throttling / Power):${NC}"
if command -v vcgencmd &> /dev/null; then
    THROTTLED=$(vcgencmd get_throttled)
    CODE=$(echo "$THROTTLED" | cut -d "=" -f 2)
    echo "   Trang thai: $THROTTLED"
    if [ "$CODE" = "0x0" ]; then
        echo -e "   -> ${GREEN}Hoan hao! Nguon dien on dinh, khong bi qua nhiet.${NC}"
    else
        # Kiem tra cac bit canh bao
        HEX=$(printf "%d" "$CODE")
        if [ $((HEX & 0x1)) -ne 0 ]; then
            echo -e "   -> ${RED}[CANH BAO] Dang bi sut nguon (Under-voltage detected)! Thay nguon/cap USB gap.${NC}"
        fi
        if [ $((HEX & 0x2)) -ne 0 ]; then
            echo -e "   -> ${RED}[CANH BAO] CPU dang bi giam tan so (ARM frequency capped)!${NC}"
        fi
        if [ $((HEX & 0x4)) -ne 0 ]; then
            echo -e "   -> ${RED}[CANH BAO] CPU dang bi bop hieu nang do qua nong (Currently throttled)!${NC}"
        fi
        if [ $((HEX & 0x8)) -ne 0 ]; then
            echo -e "   -> ${YELLOW}[THONG BAO] CPU cham nguong nhiet mem 60°C (Soft temperature limit active).${NC}"
        fi
        if [ $((HEX & 0x10000)) -ne 0 ]; then
            echo -e "   -> ${YELLOW}[LICH SU] Tung bi sut nguon trong qua trinh hoat dong.${NC}"
        fi
        if [ $((HEX & 0x40000)) -ne 0 ]; then
            echo -e "   -> ${YELLOW}[LICH SU] Tung bi bop hieu nang do qua nhiet (>80°C).${NC}"
        fi
        if [ $((HEX & 0x80000)) -ne 0 ]; then
            echo -e "   -> ${YELLOW}[LICH SU] Tung cham nguong nhiet mem 60°C (Soft temperature limit).${NC}"
        fi
    fi
else
    echo "   Khong tim thay lenh vcgencmd."
fi
echo ""

# 3. TAI HE THONG & CPU LOAD
echo -e "${YELLOW}3. Tai he thong (Load Average & Uptime):${NC}"
UPTIME_STR=$(uptime)
echo "   $UPTIME_STR"
# Lay load avg 1m, 5m, 15m
LOAD1=$(cat /proc/loadavg | awk '{print $1}')
echo "   Load 1 phut: $LOAD1 (Tren Pi 3B+ co 4 nhan, duoi 3.5 la an toan)"
echo ""

# 4. RAM VA SWAP
echo -e "${YELLOW}4. Bo nho RAM & Swap:${NC}"
free -h | awk 'NR<=2 {print "   " $0} NR==3 {print "   " $0}'
echo ""

# 5. DUNG LUONG THE NHO (DISK USAGE)
echo -e "${YELLOW}5. Dung luong the nho SD Card:${NC}"
df -h / | awk 'NR==1 {print "   " $0} NR==2 {print "   " $0}'
echo ""

# 6. DOCKER CONTAINERS
echo -e "${YELLOW}6. Trang thai cac Container Docker:${NC}"
if command -v docker &> /dev/null; then
    docker stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.MemPerc}}\t{{.BlockIO}}" | sed 's/^/   /'
else
    echo "   Docker chua duoc cai dat hoac chua chay."
fi
echo ""

# 7. KIEM TRA PHAN CUNG USB & DRIVER RS485 (TTYUSB)
echo -e "${YELLOW}7. Kiem tra phan cung USB & Driver Serial (RS485):${NC}"

# Danh sach thiet bi USB Modbus dang nhan
USB_DEVS=$(ls /dev/ttyUSB* 2>/dev/null)
if [ -n "$USB_DEVS" ]; then
    echo -e "   Cac cong RS485 dang ket noi: ${GREEN}$USB_DEVS${NC}"
else
    echo -e "   Cac cong RS485 dang ket noi: ${RED}Khong tim thay /dev/ttyUSB* nao!${NC}"
fi

# Kiem tra vung nho Kernel Driver (Slab memory)
SUNRECLAIM_KB=$(grep "SUnreclaim:" /proc/meminfo | awk '{print $2}')
if [ -n "$SUNRECLAIM_KB" ]; then
    SUNRECLAIM_MB=$((SUNRECLAIM_KB / 1024))
    echo -n "   Vung nho Driver Kernel (SUnreclaim): ${SUNRECLAIM_MB} MB -> "
    if [ "$SUNRECLAIM_MB" -lt 45 ]; then
        echo -e "${GREEN}Binh thuong (Khong ro ri RAM driver)${NC}"
    else
        echo -e "${RED}[CANH BAO] Cao bat thuong! Co the driver USB bi leak RAM.${NC}"
    fi
fi

# Kiem tra cac loi nghiem trong cua USB trong Kernel logs (dmesg)
USB_ERRORS=$(dmesg 2>/dev/null | grep -E -i "disconnect|disabled by hub|cannot submit urb|over-current|reset high-speed|usb.*error" | tail -n 3)
if [ -z "$USB_ERRORS" ]; then
    echo -e "   Loi phan cung USB (Kernel logs): ${GREEN}Khong co loi ngat ket noi hay sup nguon USB.${NC}"
else
    echo -e "   Loi phan cung USB (Kernel logs): ${RED}[CHU Y CO LOI]${NC}"
    echo "$USB_ERRORS" | sed 's/^/      /'
fi

echo ""
echo -e "${CYAN}====================================================${NC}"
