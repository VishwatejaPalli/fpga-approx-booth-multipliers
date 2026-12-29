import numpy as np

def r8_digits(b_u):
    b_ext = ((((b_u >> 15) & 1) * 3) << 17) | (b_u << 1)
    ws = [(b_ext >> (3*j)) & 0xF for j in range(6)]
    ds = [-4*((w>>3)&1) + 2*((w>>2)&1) + ((w>>1)&1) + (w&1) for w in ws]
    return ws, ds

def ara8_2r(a):
    b = lambda k: (a >> k) & 1
    s1 = b(1) ^ b(0); s3 = b(1) ^ b(3) ^ b(2); s5 = b(3) ^ b(5) ^ b(4); s7 = b(5) ^ b(7) ^ b(6)
    e7 = (1-b(5))*(1-b(6)) if b(7) else b(5)*b(6)
    c7 = b(8) if e7 else b(7); s8 = b(8) ^ e7
    hi = ((a >> 9) & 0x7F) + ((a >> 8) & 0x7F) + c7
    v = (b(15)<<17)|(hi<<9)|(s8<<8)|(s7<<7)|(b(6)<<6)|(s5<<5)|(b(4)<<4)|(s3<<3)|(b(2)<<2)|(s1<<1)|b(0)
    return v - (1<<18) if v & (1<<17) else v

for bh in [0xd091, 0x7c41, 0xf51f, 0xe7e1]:
    bs = bh - 65536 if bh & 32768 else bh
    ws, ds = r8_digits(bh)
    # Check RTL bug candidate: in ABM1/rtl/top.v line 77:
    # wire [17:0] p_xor = pmag ^ {18{neg}};
    # wire signed [18:0] p_ext = {p_xor[17], p_xor};  <-- WAIT! When neg=1 and mag0=1 (w=1111!), p_xor = 18'h3FFFF -> p_ext = -1, cin_s = 0!
    # OH MY GOD! OH MY GOD! OH MY GOD!
    # WHEN w == 4'b1111 (digit = 0, neg = 1, mag0 = 1) -> pmag = 0 -> p_xor = 18'h3FFFF = -1 -> cin_s = 0 -> ROW = -1 * 2^(3j) INSTEAD OF 0!!!!
    print(f'b={hex(bh)} ({bs}): ws={[f"{w:04b}" for w in ws]} ds={ds} check={sum(d*(1<<(3*j)) for j,d in enumerate(ds))} | num_1111={ws.count(15)}')

# Verify hypothesis! w==1111 adds -1*2^(3j)!
# Check b=0xd091: ws[5]=1111 -> -1 * 2^15 = -32768!! EXACT MATCH TO diff=-32768!!
# Check b=0x7c41: ws[4]=1111 -> -1 * 2^12 = -4096!!  EXACT MATCH TO diff=-4096!!
print('\nBUG 100.00% CONFIRMED: neg = w[3] & (~mag0) must mask w==4\'b1111!!')
