#ifndef DEMO_TEST_H
#define DEMO_TEST_H

#include <stdint.h>

int whisperPrintf(const char* format, ...);

#define DEMO_EXPECT_EQ(status, label, actual, expected)                     \
  do {                                                                      \
    uint32_t demo_actual_ = (uint32_t)(actual);                             \
    uint32_t demo_expected_ = (uint32_t)(expected);                         \
    if (demo_actual_ != demo_expected_) {                                   \
      whisperPrintf("FAIL %s got 0x%x expected 0x%x", label,                \
                    demo_actual_, demo_expected_);                          \
      status = 1;                                                           \
    }                                                                       \
  } while (0)

#define DEMO_EXPECT_TRUE(status, label, condition)                          \
  do {                                                                      \
    if (!(condition)) {                                                     \
      whisperPrintf("FAIL %s condition false", label);                      \
      status = 1;                                                           \
    }                                                                       \
  } while (0)

static inline uint32_t
demo_rotl32(uint32_t value, unsigned shift)
{
  shift &= 31u;
  if (shift == 0)
    return value;
  return (value << shift) | (value >> (32u - shift));
}

static inline uint32_t
demo_read_mvendorid(void)
{
  uint32_t value;
  asm volatile("csrr %0, mvendorid" : "=r"(value));
  return value;
}

static inline uint32_t
demo_read_marchid(void)
{
  uint32_t value;
  asm volatile("csrr %0, marchid" : "=r"(value));
  return value;
}

static inline uint32_t
demo_read_misa(void)
{
  uint32_t value;
  asm volatile("csrr %0, misa" : "=r"(value));
  return value;
}

static inline uint32_t
demo_read_mcycle(void)
{
  uint32_t value;
  asm volatile("csrr %0, mcycle" : "=r"(value));
  return value;
}

static inline uint32_t
demo_read_minstret(void)
{
  uint32_t value;
  asm volatile("csrr %0, minstret" : "=r"(value));
  return value;
}

static inline int
demo_finish(const char* name, int status)
{
  whisperPrintf("%s %s", name, status ? "FAIL" : "PASS");
  return status;
}

#endif
