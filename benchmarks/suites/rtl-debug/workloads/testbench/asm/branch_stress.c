#include "demo_test.h"

int
main(void)
{
  int status = 0;
  uint32_t acc = 0x12345678u;

  for (uint32_t i = 0; i < 128; ++i) {
    if (i & 1u)
      acc += i * 3u + 1u;
    else
      acc ^= i << 5;

    if ((i % 3u) == 0)
      acc = demo_rotl32(acc ^ 0x9e3779b9u, 3);
    else if ((i % 3u) == 1)
      acc += (acc >> 7) ^ 0x013579bdu;
    else
      acc -= i * 11u;

    if ((acc & 0xfu) == 0)
      acc ^= 0xa5a5a5a5u;
  }

  DEMO_EXPECT_EQ(status, "branch_checksum", acc, 0xbb3fbf5cu);
  return demo_finish("branch_stress", status);
}
