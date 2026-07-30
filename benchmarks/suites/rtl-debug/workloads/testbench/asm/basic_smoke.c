#include "demo_test.h"

int
main(void)
{
  int status = 0;
  volatile uint32_t mem[4];
  uint32_t acc = 0xA5A5A5A5u;

  for (uint32_t i = 0; i < 16; ++i) {
    acc += i * 3u;
    acc ^= (i << 2);
    acc = demo_rotl32(acc, 1);
  }

  for (uint32_t i = 0; i < 4; ++i)
    mem[i] = acc ^ (i * 0x11111111u);

  uint32_t checksum = 0;
  for (uint32_t i = 0; i < 4; ++i)
    checksum += mem[i];

  DEMO_EXPECT_EQ(status, "basic_checksum", checksum, 0x78777676u);
  return demo_finish("basic_smoke", status);
}
