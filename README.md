# Tracker Hafalan CCNA 200-301 — Bot Telegram Otomatis

## Aturan Update Bertahap (WAJIB Setiap Selesai Lab Baru)
Setiap kali selesai praktik 1 Lab baru di Cisco Packet Tracer (Lab 11 s/d Lab 41):
1. Tambahkan 2–3 kartu bilingual (`lab`, `topic`, `en_q`, `id_q`, `answer`, `trick`, `vocab`) ke `Hafalan_CCNA_Master_Bilingual_Exam.json`.
2. Pastikan format JSON valid dan HTML tag seimbang.
3. Jalankan `git add . && git commit -m "Add Lab X flashcards" && git push origin main` agar otomatis masuk jadwal Telegram 5×/hari (`09:00, 12:00, 15:00, 18:00, 21:00 WIB`).

## Status Lab yang Sudah Masuk Bot Telegram
- [x] Lab 1 – Lab 5 (Batch 1)
- [x] Lab 6 – Lab 10 (Batch 2)
- [x] Lab 11 (DHCP Server di Router)
- [x] Lab 12 (Switch Virtual Interface / SVI)
- [x] Lab 13 (DHCP di MLS)
- [x] Lab 14 (Trunk di MLS)
- [x] Lab 15 (Port Security)
- [x] Lab 16 (Spanning Tree Protocol / STP & PVST)
- [x] Lab 17 (Spanning Tree PortFast)
- [x] Lab 18 (EtherChannel LACP)
- [x] Lab 19 (EtherChannel PAgP)
- [x] Lab 20 (EtherChannel Layer 3)
- [x] Lab 21 (Enable Telnet di Switch)
- [x] Lab 22 (Enable SSH di Switch — Bab 2 Switching TAMAT!)
- [x] Lab 23 (Static Routing — Skenario 1)
- [x] Lab 24 (Static Routing — Skenario 2: 3 Router)
- [x] Lab 25 (Dynamic Routing OSPF — Skenario 1)
- [x] Lab 26 (Dynamic Routing OSPF — Skenario 2: Interface-Level & ECMP)
- [x] Lab 27 (Dynamic Routing EIGRP — DUAL & AD 90)
- [x] Lab 28 (Standard Access List — Skenario 1: Permit Host & Implicit Deny)
- [x] Lab 29 (Standard Access List — Skenario 2: Wildcard 0.0.0.3, Permit Any & Top-Down)
- [x] Lab 30 (Named Standard Access List — Case-Sensitive & Sequence Number)
- [x] Lab 31 (Standard ACL Blokir Telnet — `access-class` di `line vty 0 4`)
- [x] Lab 32 (Extended ACL — Skenario 1: Blokir ICMP & `permit ip any any`)
- [x] Lab 33 (Extended ACL — Skenario 2: Filter Port HTTPS `eq 443` & Port CCNA)
- [x] Lab 34 (Static NAT — 1-to-1, Inside Local vs Inside Global)
- [x] Lab 35 (Dynamic NAT — ACL + NAT Pool & Pool Exhaustion)
- [x] Lab 36 (NAT Overload / PAT — Many-to-One `interface fa0/1 overload`)
- [x] Lab 37 (Port Forwarding / Static PAT — `tcp 192.168.1.4 80 12.12.12.1 800`)
- [x] Lab 38 (GRE Tunnel — `interface tunnel 0`, Encapsulation & GRE over IPsec)
- [x] Lab 39 (HSRP — FHRP, Virtual IP, Priority 105, Preempt & VRRP)
- [x] Lab 40 (IPv6 Static Routing — `ipv6 unicast-routing` & 4 Prefix IPv6)
- [x] Lab 41 (WLC — CAPWAP UDP 5246/5247, DHCP Option 43, Trunk & SSID/VLAN — **100% TAMAT SELURUH BUKU!**)
