# This program was modified by Ilia Mchedlisvhili n01691190
import socket
import argparse
import struct

TYPE_DATA = 0
TYPE_ACK = 1
TYPE_FIN = 2

DATA_HDR_FMT = "!BIH"
ACK_HDR_FMT = "!BI"

DATA_HDR_SIZE = struct.calcsize(DATA_HDR_FMT)
ACK_HDR_SIZE = struct.calcsize(ACK_HDR_FMT)

RECV_BUF_SIZE = 65535

def make_ack(seq: int) -> bytes:
    return struct.pack(ACK_HDR_FMT, TYPE_ACK, seq)

def parse_packet(packet: bytes):
    if len(packet) < 1:
        return None

    ptype = packet[0]

    if ptype == TYPE_DATA:
        if len(packet) < DATA_HDR_SIZE:
            return None
        _, seq, length = struct.unpack(DATA_HDR_FMT, packet[:DATA_HDR_SIZE])
        payload = packet[DATA_HDR_SIZE:DATA_HDR_SIZE + length]
        return ("DATA", seq, payload)

    if ptype == TYPE_FIN:
        if len(packet) < ACK_HDR_SIZE:
            return None
        _, seq = struct.unpack(ACK_HDR_FMT, packet[:ACK_HDR_SIZE])
        return ("FIN", seq, b"")

    return None

def run_server(port: int, output_file: str):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("", port))
    print(f"[*] Server listening on port {port}")
    print(f"[*] Output file: {output_file}")

    expected_seq = 0
    buffer = {}
    fin_seq = None

    with open(output_file, "wb") as f:
        while True:
            packet, addr = sock.recvfrom(RECV_BUF_SIZE)
            parsed = parse_packet(packet)
            if not parsed:
                continue

            kind, seq, data = parsed

            if kind == "DATA":
                if seq == expected_seq:
                    f.write(data)
                    expected_seq += 1
                    while expected_seq in buffer:
                        f.write(buffer.pop(expected_seq))
                        expected_seq += 1
                elif seq > expected_seq:
                    if seq not in buffer:
                        buffer[seq] = data
                # if seq < expected_seq: duplicate, ignore

                # cumulative ACK: ACK last in-order chunk = expected_seq-1
                sock.sendto(make_ack(expected_seq - 1), addr)

            elif kind == "FIN":
                fin_seq = seq
                sock.sendto(make_ack(fin_seq), addr)
                if expected_seq == fin_seq:
                    print("[*] FIN received and all data written. Done.")
                    break

    sock.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Reliable UDP File Receiver (Go-Back-N)")
    parser.add_argument("--port", type=int, default=12001)
    parser.add_argument("--output", type=str, default="received.jpg")
    args = parser.parse_args()

    run_server(args.port, args.output)
