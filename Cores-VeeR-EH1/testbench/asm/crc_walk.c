#include "demo_test.h"

int
main(void)
{
  int status = 0;
  const char payload[] = "VEER EH1 AMD DEMO CRC PAYLOAD";
  uint32_t crc = 0;

  for (uint32_t i = 0; payload[i] != 0; ++i) {
    crc ^= (uint8_t)payload[i];
    for (uint32_t bit = 0; bit < 8; ++bit) {
      if (crc & 1u)
        crc = (crc >> 1) ^ 0xedb88320u;
      else
        crc >>= 1;
    }
  }

  DEMO_EXPECT_EQ(status, "crc_checksum", crc, 0xc9222738u);
  return demo_finish("crc_walk", status);
}
