#include "demo_test.h"

int
main(void)
{
  int status = 0;
  uint32_t acc = 0x10203040u;

  for (uint32_t i = 0; i < 64; ++i) {
    acc = acc + (acc << 3) + i;
    acc ^= acc >> 5;
    acc += 0x11111111u;
  }

  DEMO_EXPECT_EQ(status, "pipeline_checksum", acc, 0x94904337u);
  return demo_finish("pipeline_hazard", status);
}
