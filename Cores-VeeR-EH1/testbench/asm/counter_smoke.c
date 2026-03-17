#include "demo_test.h"

int
main(void)
{
  int status = 0;
  uint32_t hist[20];
  uint32_t a = 0;
  uint32_t b = 1;
  uint32_t checksum = 0;
  uint32_t mcycle0 = demo_read_mcycle();
  uint32_t minstret0 = demo_read_minstret();

  for (uint32_t i = 0; i < 20; ++i) {
    hist[i] = a;
    uint32_t next = a + b;
    a = b;
    b = next;
  }

  for (uint32_t i = 0; i < 20; ++i)
    checksum += hist[i] ^ (i * 9u);

  uint32_t mcycle1 = demo_read_mcycle();
  uint32_t minstret1 = demo_read_minstret();

  DEMO_EXPECT_EQ(status, "counter_checksum", checksum, 0x00002d95u);
  DEMO_EXPECT_TRUE(status, "counter_mcycle", mcycle1 > mcycle0);
  DEMO_EXPECT_TRUE(status, "counter_minstret", minstret1 > minstret0);

  return demo_finish("counter_smoke", status);
}
