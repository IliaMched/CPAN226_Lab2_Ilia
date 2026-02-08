
## Buffer Logic Explanation

The server uses a sequence-based buffering mechanism to handle out-of-order packet delivery. 
It maintains an expected sequence number that represents the next packet that should be written to disk. 
When a packet arrives with the expected sequence number, the server writes it immediately and increments the expected value. 
If a packet arrives with a higher sequence number, it is temporarily stored in a buffer. 
After writing a packet, the server checks the buffer to see if subsequent packets are already available and writes them in order. 
This process continues until no more in-order packets are available, ensuring the file is reconstructed correctly even when packets arrive out of order.

<img width="2558" height="1439" alt="Screenshot 2026-02-07 213054" src="https://github.com/user-attachments/assets/2f714a4e-1e7c-4ac2-935b-97fdfa194328" />
<img width="2558" height="1439" alt="Screenshot 2026-02-07 212524" src="https://github.com/user-attachments/assets/24b92584-a756-4de8-b0e0-2a502f8482dd" />
<img width="2559" height="1439" alt="Screenshot 2026-02-07 204121" src="https://github.com/user-attachments/assets/afe8521a-0deb-402c-b9c0-5e3ad53cb192" />
<img width="2545" height="1439" alt="Screenshot 2026-02-07 203626" src="https://github.com/user-attachments/assets/fc1246f8-4f24-499f-bb21-5c48445303b0" />
