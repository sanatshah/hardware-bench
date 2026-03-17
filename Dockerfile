FROM matrixdotorg/synapse:latest

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    bash \
    binutils-riscv64-unknown-elf \
    build-essential \
    ca-certificates \
    curl \
    gcc-riscv64-unknown-elf \
    git \
    jq \
    make \
    perl \
    python3 \
    python3-pip \
    verilator \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace/Cores-VeeR-EH1

ENV RV_ROOT=/workspace/Cores-VeeR-EH1
ENV PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

CMD ["bash", "-lc", "sleep infinity"]
