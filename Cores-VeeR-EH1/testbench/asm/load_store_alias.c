#include "demo_test.h"

int
main(void)
{
  int status = 0;
  volatile uint32_t buffer[16];
  uint32_t checksum = 0;

  for (uint32_t i = 0; i < 16; ++i)
    buffer[i] = 0;

  for (uint32_t i = 0; i < 64; ++i) {
    uint32_t slot = i & 7u;
    buffer[slot] = 0x1000u + i * 17u;
    buffer[(slot + 8u) & 15u] = buffer[slot] ^ 0x55aa00ffu;

    uint32_t read0 = buffer[slot];
    uint32_t read1 = buffer[(slot + 1u) & 7u];
    checksum += read0 ^ (read1 << 1) ^ i;
  }

  DEMO_EXPECT_EQ(status, "alias_checksum", checksum, 0x000be818u);
  return demo_finish("load_store_alias", status);
}
