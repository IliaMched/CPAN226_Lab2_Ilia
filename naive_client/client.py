# This program was modified by Ilia Mchedlisvhili n01691190
import socket
import argparse
import os
import struct
import time

TYPE_DATA = 0
TYPE_ACK = 1
TYPE_FIN = 2

DATA_HDR_FMT = "!BIH"   # type, seq, length
ACK_HDR_FMT = "!BI"     # type, seq

DATA_HDR_SIZE = struct.calcsize(DATA_HDR_FMT)
ACK_HDR_SIZE = struct.calcsize(ACK_HDR_FMT)

CHUNK_SIZE = 1400
WINDOW_SIZE = 50
TIMEOUT_S = 0.08

def make_data_packet(seq: int, payload: bytes) -> bytes:
    return struct.pack(DATA_HDR_FMT, TYPE_DATA, seq, len(payload)) + payload

def make_fin_packet(seq: int) -> bytes:
    return struct.pack(ACK_HDR_FMT, TYPE_FIN, seq)

def parse_ack(packet: bytes):
    if len(packet) < ACK_HDR_SIZE:
        return None, None
    ptype, seq = struct.unpack(ACK_HDR_FMT, packet[:ACK_HDR_SIZE])
    return ptype, seq

def run_client(target_ip: str, target_port: int, input_file: str) -> None:
    if not os.path.exists(input_file):
        print(f"[!] Error: File '{input_file}' not found.")
        return

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(TIMEOUT_S)
    server_address = (target_ip, target_port)

    # Read entire file into chunks (simple and fine for 11MB)
    chunks = []
    with open(input_file, "rb") as f:
        while True:
            data = f.read(CHUNK_SIZE)
            if not data:
                break
            chunks.append(data)

    total = len(chunks)
    print(f"[*] Sending {input_file} in {total} chunks to {target_ip}:{target_port}")

    base = 0
    next_seq = 0
    unacked = {}  # seq -> (packet, last_sent_time)

    def send_packet(seq):
        pkt = make_data_packet(seq, chunks[seq])
        sock.sendto(pkt, server_address)
        unacked[seq] = (pkt, time.time())

    while base < total:
        # Fill window
        while next_seq < total and next_seq < base + WINDOW_SIZE:
            send_packet(next_seq)
            next_seq += 1

        # Try receive ACK
        try:
            resp, _ = sock.recvfrom(1024)
            rtype, rseq = parse_ack(resp)
            if rtype == TYPE_ACK and rseq is not None:
                # cumulative ack: everything up to rseq is received in order
                if rseq >= base:
                    for s in range(base, rseq + 1):
                        unacked.pop(s, None)
                    base = rseq + 1
                    if base % 200 == 0 or base == total:
                        print(f"[*] ACKed up to {base}/{total}")
        except socket.timeout:
            pass

        # Timeout retransmit: Go-Back-N from base
        if base in unacked:
            _, sent_time = unacked[base]
            if time.time() - sent_time >= TIMEOUT_S:
                for s in range(base, next_seq):
                    pkt, _ = unacked.get(s, (None, None))
                    if pkt is not None:
                        sock.sendto(pkt, server_address)
                        unacked[s] = (pkt, time.time())

    # FIN
    fin_seq = total
    fin_pkt = make_fin_packet(fin_seq)

    while True:
        sock.sendto(fin_pkt, server_address)
        try:
            resp, _ = sock.recvfrom(1024)
            rtype, rseq = parse_ack(resp)
            if rtype == TYPE_ACK and rseq == fin_seq:
                break
        except socket.timeout:
            continue

    print("[*] File transmission complete.")
    sock.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Reliable UDP File Sender (Go-Back-N)")
    parser.add_argument("--target_ip", type=str, default="127.0.0.1")
    parser.add_argument("--target_port", type=int, default=12000)
    parser.add_argument("--file", type=str, required=True)
    args = parser.parse_args()

    run_client(args.target_ip, args.target_port, args.file)
