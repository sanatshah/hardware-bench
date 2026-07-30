FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

ARG XPACK_GCC_VERSION=14.2.0-3
ARG TARGETARCH
ARG XPACK_ARCH=${TARGETARCH}
ARG XPACK_GCC_URL=https://github.com/xpack-dev-tools/riscv-none-elf-gcc-xpack/releases/download/v${XPACK_GCC_VERSION}/xpack-riscv-none-elf-gcc-${XPACK_GCC_VERSION}-linux-${XPACK_ARCH}.tar.gz
ARG XPACK_ROOT=/opt/xpack/xpack-riscv-none-elf-gcc-${XPACK_GCC_VERSION}

RUN apt-get update && apt-get install -y --no-install-recommends \
    bash \
    build-essential \
    ca-certificates \
    curl \
    git \
    jq \
    make \
    perl \
    python3 \
    ripgrep \
    verilator \
    && rm -rf /var/lib/apt/lists/*

RUN curl -fsSL -o /tmp/xpack-riscv-gcc.tar.gz "${XPACK_GCC_URL}" \
    && mkdir -p /opt/xpack \
    && tar xzf /tmp/xpack-riscv-gcc.tar.gz -C /opt/xpack \
    && rm /tmp/xpack-riscv-gcc.tar.gz

ENV PATH="${XPACK_ROOT}/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

RUN for tool in gcc g++ as ld objcopy objdump cpp ar ranlib nm strip; do \
      ln -sf "${XPACK_ROOT}/bin/riscv-none-elf-${tool}" "/usr/local/bin/riscv64-unknown-elf-${tool}"; \
    done

WORKDIR /workspace

CMD ["bash", "-lc", "sleep infinity"]
