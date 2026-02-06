#!/bin/bash

# OSINT Recon Wrapper Script
# Makes running OSINT reconnaissance easy and organized

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
OSINT_SCRIPT="$SCRIPT_DIR/osint_recon.py"
REPORTS_DIR="$SCRIPT_DIR/reports"

# Create reports directory if it doesn't exist
mkdir -p "$REPORTS_DIR"

# Banner
show_banner() {
    echo -e "${BLUE}"
    echo "╔═══════════════════════════════════════════════════════╗"
    echo "║           OSINT RECON - Wrapper Script                ║"
    echo "╚═══════════════════════════════════════════════════════╝"
    echo -e "${NC}"
}

# Show usage
show_usage() {
    echo -e "${YELLOW}Usage:${NC}"
    echo "  ./osint.sh <domain>              Run OSINT scan on a domain"
    echo "  ./osint.sh -l                    List all previous reports"
    echo "  ./osint.sh -r <report_file>      View a specific report"
    echo "  ./osint.sh -h                    Show this help"
    echo ""
    echo -e "${YELLOW}Examples:${NC}"
    echo "  ./osint.sh example.com"
    echo "  ./osint.sh scanme.nmap.org"
    echo "  ./osint.sh -l"
    echo ""
}

# List all reports
list_reports() {
    echo -e "${GREEN}[+] Available Reports:${NC}"
    echo ""
    
    if [ -z "$(ls -A $REPORTS_DIR 2>/dev/null)" ]; then
        echo -e "${YELLOW}No reports found yet.${NC}"
        return
    fi
    
    cd "$REPORTS_DIR"
    ls -lht *.txt 2>/dev/null | awk '{print $9, "("$6, $7, $8")"}'
    cd - > /dev/null
}

# View a specific report
view_report() {
    local report_file="$1"
    
    if [ ! -f "$REPORTS_DIR/$report_file" ]; then
        echo -e "${RED}[-] Report not found: $report_file${NC}"
        echo ""
        list_reports
        return 1
    fi
    
    echo -e "${GREEN}[+] Viewing report: $report_file${NC}"
    echo ""
    less "$REPORTS_DIR/$report_file"
}

# Run OSINT scan
run_scan() {
    local domain="$1"
    
    # Validate domain
    if [ -z "$domain" ]; then
        echo -e "${RED}[-] Error: No domain specified${NC}"
        echo ""
        show_usage
        exit 1
    fi
    
    # Check if script exists
    if [ ! -f "$OSINT_SCRIPT" ]; then
        echo -e "${RED}[-] Error: osint_recon.py not found${NC}"
        exit 1
    fi
    
    echo -e "${GREEN}[+] Starting OSINT reconnaissance on: $domain${NC}"
    echo ""
    
    # Run the Python script
    python3 "$OSINT_SCRIPT" "$domain"
    
    # Move the generated report to reports directory
    latest_report=$(ls -t osint_report_*.txt 2>/dev/null | head -1)
    if [ -n "$latest_report" ]; then
        mv "$latest_report" "$REPORTS_DIR/"
        echo ""
        echo -e "${GREEN}[+] Report moved to: $REPORTS_DIR/$latest_report${NC}"
        echo -e "${YELLOW}[!] View with: ./osint.sh -r $latest_report${NC}"
    fi
}

# Quick scan mode (skip theHarvester)
quick_scan() {
    local domain="$1"
    echo -e "${GREEN}[+] Running quick scan (skipping theHarvester)...${NC}"
    echo "n" | python3 "$OSINT_SCRIPT" "$domain"
    
    latest_report=$(ls -t osint_report_*.txt 2>/dev/null | head -1)
    if [ -n "$latest_report" ]; then
        mv "$latest_report" "$REPORTS_DIR/"
        echo ""
        echo -e "${GREEN}[+] Report saved: $REPORTS_DIR/$latest_report${NC}"
    fi
}

# Main script logic
show_banner

case "$1" in
    -h|--help)
        show_usage
        ;;
    -l|--list)
        list_reports
        ;;
    -r|--report)
        if [ -z "$2" ]; then
            echo -e "${RED}[-] Error: No report file specified${NC}"
            echo ""
            list_reports
            exit 1
        fi
        view_report "$2"
        ;;
    -q|--quick)
        if [ -z "$2" ]; then
            echo -e "${RED}[-] Error: No domain specified${NC}"
            show_usage
            exit 1
        fi
        quick_scan "$2"
        ;;
    "")
        show_usage
        ;;
    *)
        run_scan "$1"
        ;;
esac
