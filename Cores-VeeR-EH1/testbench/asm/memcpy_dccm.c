#include "demo_test.h"

static volatile uint32_t src[64];
static volatile uint32_t dst[64];

int
main(void)
{
  int status = 0;
  uint32_t seed = 1u;
  uint32_t checksum = 0;

  for (uint32_t i = 0; i < 64; ++i) {
    seed = seed * 1664525u + 1013904223u;
    src[i] = seed ^ (i * 0x0010203u);
    dst[i] = 0;
  }

  for (uint32_t i = 0; i < 64; ++i)
    dst[i] = src[i];

  for (uint32_t i = 0; i < 64; ++i) {
    if (dst[i] != src[i]) {
      whisperPrintf("FAIL memcpy_dccm mismatch %u got 0x%x expected 0x%x",
                    i, dst[i], src[i]);
      status = 1;
      break;
    }
    checksum += dst[i] ^ (i * 13u);
  }

  DEMO_EXPECT_EQ(status, "memcpy_checksum", checksum, 0x95e03960u);
  return demo_finish("memcpy_dccm", status);
}
