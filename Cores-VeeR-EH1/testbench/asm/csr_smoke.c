#include "demo_test.h"

int
main(void)
{
  int status = 0;
  uint32_t mvendorid = demo_read_mvendorid();
  uint32_t marchid = demo_read_marchid();
  uint32_t misa = demo_read_misa();
  uint32_t mcycle0 = demo_read_mcycle();
  uint32_t minstret0 = demo_read_minstret();

  for (volatile uint32_t i = 0; i < 64; ++i)
    asm volatile("" ::: "memory");

  uint32_t mcycle1 = demo_read_mcycle();
  uint32_t minstret1 = demo_read_minstret();

  DEMO_EXPECT_EQ(status, "mvendorid", mvendorid, 0x45u);
  DEMO_EXPECT_EQ(status, "marchid", marchid, 0x0bu);
  DEMO_EXPECT_EQ(status, "misa", misa, 0x40001104u);
  DEMO_EXPECT_TRUE(status, "mcycle_increments", mcycle1 > mcycle0);
  DEMO_EXPECT_TRUE(status, "minstret_increments", minstret1 > minstret0);

  return demo_finish("csr_smoke", status);
}
