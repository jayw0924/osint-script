#!/usr/bin/env python3
"""
OSINT Reconnaissance Tool
Gathers public information about a target domain
"""

import sys
import os
import json
import subprocess
import socket
from datetime import datetime
import whois
import dns.resolver
import requests

# Colors for terminal output
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    END = '\033[0m'
    BOLD = '\033[1m'

def print_banner():
    banner = f"""
{Colors.BLUE}
╔═══════════════════════════════════════════════════════╗
║           OSINT RECONNAISSANCE TOOL                   ║
║           Ethical Use Only                            ║
╚═══════════════════════════════════════════════════════╝
{Colors.END}
    """
    print(banner)

def print_section(title):
    print(f"\n{Colors.HEADER}{Colors.BOLD}[*] {title}{Colors.END}")
    print("=" * 60)

def print_info(label, value):
    print(f"{Colors.GREEN}[+]{Colors.END} {label}: {value}")

def print_error(message):
    print(f"{Colors.RED}[-]{Colors.END} {message}")

def print_warning(message):
    print(f"{Colors.YELLOW}[!]{Colors.END} {message}")

# 1. WHOIS Lookup
def whois_lookup(domain):
    print_section("WHOIS Information")
    try:
        w = whois.whois(domain)
        
        if w.domain_name:
            print_info("Domain Name", w.domain_name)
        if w.registrar:
            print_info("Registrar", w.registrar)
        if w.creation_date:
            print_info("Creation Date", w.creation_date)
        if w.expiration_date:
            print_info("Expiration Date", w.expiration_date)
        if w.name_servers:
            print_info("Name Servers", ", ".join(w.name_servers) if isinstance(w.name_servers, list) else w.name_servers)
        if w.org:
            print_info("Organization", w.org)
        if w.emails:
            print_info("Emails", ", ".join(w.emails) if isinstance(w.emails, list) else w.emails)
            
        return w
    except Exception as e:
        print_error(f"WHOIS lookup failed: {str(e)}")
        return None

# 2. DNS Records
def dns_lookup(domain):
    print_section("DNS Records")
    record_types = ['A', 'AAAA', 'MX', 'NS', 'TXT', 'SOA']
    
    results = {}
    for record_type in record_types:
        try:
            answers = dns.resolver.resolve(domain, record_type)
            results[record_type] = [str(rdata) for rdata in answers]
            print_info(f"{record_type} Records", "\n    " + "\n    ".join(results[record_type]))
        except dns.resolver.NoAnswer:
            pass
        except Exception as e:
            print_error(f"{record_type} lookup failed: {str(e)}")
    
    return results

# 3. Subdomain Enumeration (basic)
def find_subdomains(domain):
    print_section("Subdomain Discovery (Common Subdomains)")
    
    common_subdomains = [
        'www', 'mail', 'ftp', 'admin', 'webmail', 'smtp', 'pop', 'ns1', 'ns2',
        'blog', 'dev', 'staging', 'api', 'test', 'portal', 'cdn', 'app', 'mobile'
    ]
    
    found_subdomains = []
    
    for sub in common_subdomains:
        subdomain = f"{sub}.{domain}"
        try:
            socket.gethostbyname(subdomain)
            found_subdomains.append(subdomain)
            print_info("Found", subdomain)
        except socket.gaierror:
            pass
    
    if not found_subdomains:
        print_warning("No common subdomains found")
    
    return found_subdomains

# 4. Port Scanning (basic - top ports)
def basic_port_scan(domain):
    print_section("Basic Port Scan (Top Ports)")
    print_warning("This may take a moment...")
    
    try:
        ip = socket.gethostbyname(domain)
        print_info("IP Address", ip)
        
        common_ports = {
            21: 'FTP', 22: 'SSH', 23: 'Telnet', 25: 'SMTP',
            53: 'DNS', 80: 'HTTP', 443: 'HTTPS', 8080: 'HTTP-Proxy',
            3306: 'MySQL', 5432: 'PostgreSQL', 3389: 'RDP'
        }
        
        open_ports = []
        
        for port, service in common_ports.items():
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1)
            result = sock.connect_ex((ip, port))
            if result == 0:
                open_ports.append(f"{port}/{service}")
                print_info(f"Port {port}", f"OPEN ({service})")
            sock.close()
        
        if not open_ports:
            print_warning("No common ports found open")
            
        return open_ports
    except Exception as e:
        print_error(f"Port scan failed: {str(e)}")
        return []

# 5. theHarvester Integration (if installed)
def run_harvester(domain):
    print_section("Email Harvesting (theHarvester)")
    
    try:
        # Check if theHarvester is installed
        result = subprocess.run(['which', 'theHarvester'], 
                              capture_output=True, text=True)
        if result.returncode != 0:
            print_warning("theHarvester not found. Install with: sudo apt install theharvester")
            return None
        
        print_warning("Running theHarvester (this may take 1-2 minutes)...")
        
        # Run theHarvester
        cmd = ['theHarvester', '-d', domain, '-b', 'google', '-l', '100']
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        
        if result.returncode == 0:
            print(result.stdout)
        else:
            print_error("theHarvester execution failed")
            
    except subprocess.TimeoutExpired:
        print_error("theHarvester timed out")
    except Exception as e:
        print_error(f"theHarvester failed: {str(e)}")

# 6. Shodan Integration (requires API key)
def shodan_lookup(domain):
    print_section("Shodan Search")
    
    api_key = os.environ.get('SHODAN_API_KEY')
    
    if not api_key:
        print_warning("SHODAN_API_KEY not set in environment")
        print_warning("Get a free API key at https://account.shodan.io/register")
        print_warning("Then set it: export SHODAN_API_KEY='your-key'")
        return None
    
    try:
        import shodan
        api = shodan.Shodan(api_key)
        
        # Get IP first
        ip = socket.gethostbyname(domain)
        
        # Shodan lookup
        host = api.host(ip)
        
        print_info("IP", host['ip_str'])
        print_info("Organization", host.get('org', 'N/A'))
        print_info("Operating System", host.get('os', 'N/A'))
        
        print(f"\n{Colors.BLUE}Open Ports:{Colors.END}")
        for item in host['data']:
            print(f"  Port: {item['port']}")
            print(f"  Banner: {item['data'][:100]}...")
            
    except ImportError:
        print_warning("Shodan library not installed: pip3 install shodan")
    except Exception as e:
        print_error(f"Shodan lookup failed: {str(e)}")

# 7. Generate Report
def generate_report(domain, data):
    print_section("Generating Report")
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"osint_report_{domain}_{timestamp}.txt"
    
    try:
        with open(filename, 'w') as f:
            f.write(f"OSINT Reconnaissance Report\n")
            f.write(f"Target: {domain}\n")
            f.write(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 60 + "\n\n")
            
            f.write(json.dumps(data, indent=2, default=str))
        
        print_info("Report saved to", filename)
        return filename
    except Exception as e:
        print_error(f"Failed to save report: {str(e)}")
        return None

# Main Function
def main():
    print_banner()
    
    if len(sys.argv) < 2:
        print(f"Usage: python3 {sys.argv[0]} <domain>")
        print(f"Example: python3 {sys.argv[0]} example.com")
        sys.exit(1)
    
    domain = sys.argv[1].replace('http://', '').replace('https://', '').split('/')[0]
    
    print(f"{Colors.BOLD}Target Domain: {domain}{Colors.END}\n")
    print_warning("Ensure you have permission to scan this domain!")
    
    input(f"{Colors.YELLOW}Press Enter to continue or Ctrl+C to abort...{Colors.END}")
    
    # Collect all data
    report_data = {
        'domain': domain,
        'timestamp': datetime.now().isoformat()
    }
    
    # Run reconnaissance
    report_data['whois'] = whois_lookup(domain)
    report_data['dns'] = dns_lookup(domain)
    report_data['subdomains'] = find_subdomains(domain)
    report_data['ports'] = basic_port_scan(domain)
    
    # Optional: theHarvester (can be slow)
    run_harvester_choice = input(f"\n{Colors.YELLOW}Run theHarvester? (slow, y/n): {Colors.END}").lower()
    if run_harvester_choice == 'y':
        run_harvester(domain)
    
    # Optional: Shodan
    if os.environ.get('SHODAN_API_KEY'):
        shodan_lookup(domain)
    
    # Generate report
    generate_report(domain, report_data)
    
    print(f"\n{Colors.GREEN}{Colors.BOLD}[✓] Reconnaissance Complete!{Colors.END}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{Colors.RED}[!] Aborted by user{Colors.END}")
        sys.exit(0)
