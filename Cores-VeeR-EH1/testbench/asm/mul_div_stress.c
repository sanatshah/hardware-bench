#include "demo_test.h"

int
main(void)
{
  int status = 0;
  uint32_t acc = 7u;

  for (uint32_t i = 1; i < 96; ++i) {
    uint32_t mul = (i * 37u) ^ 0x55aau;
    uint32_t div = (i % 7u) + 3u;
    acc += mul * div;
    acc ^= mul / div;
    acc += mul % div;
  }

  DEMO_EXPECT_EQ(status, "mul_div_checksum", acc, 0x00c1d930u);
  return demo_finish("mul_div_stress", status);
}
