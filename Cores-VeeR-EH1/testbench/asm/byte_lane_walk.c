#include "demo_test.h"

int
main(void)
{
  int status = 0;
  volatile uint8_t bytes[32];
  uint32_t checksum = 0;

  for (uint32_t i = 0; i < 32; ++i)
    bytes[i] = (uint8_t)(i * 7u + 3u);

  for (uint32_t i = 0; i < 32; i += 4) {
    uint32_t word = (uint32_t)bytes[i]
                    | ((uint32_t)bytes[i + 1] << 8)
                    | ((uint32_t)bytes[i + 2] << 16)
                    | ((uint32_t)bytes[i + 3] << 24);
    checksum ^= word;
  }

  DEMO_EXPECT_EQ(status, "byte_lane_checksum", checksum, 0x2060a0e0u);
  return demo_finish("byte_lane_walk", status);
}
