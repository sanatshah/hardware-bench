#include "demo_test.h"

int
main(void)
{
  int status = 0;
  volatile uint32_t scratch[64];
  uint32_t checksum = 0;

  for (uint32_t i = 0; i < 64; ++i)
    scratch[i] = (i * i) + (0x33u * i) + 0x1234u;

  for (uint32_t i = 0; i < 64; ++i)
    checksum += scratch[i] ^ ((63u - i) << 4);

  DEMO_EXPECT_EQ(status, "stack_checksum", checksum, 0x00075f00u);
  return demo_finish("stack_walk", status);
}
