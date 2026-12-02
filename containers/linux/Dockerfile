ARG SWIFT_IMAGE=docker.io/library/swift:6.4.3-noble@sha256:2bc2056cd84d930f86b8a292858f7696b0e469e95d06cd74f4a542666dd32222
FROM ${SWIFT_IMAGE}
RUN timeout 180 apt-get update -qq && timeout 300 env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends python3 python3-pil clang-18 lld-18 nodejs && rm -rf /var/lib/apt/lists/*
RUN groupadd --gid 10001 canvas && useradd --uid 10001 --gid 10001 --create-home canvas && mkdir /work && chown canvas:canvas /work
WORKDIR /opt/libre-canvas
COPY . /opt/libre-canvas/
RUN chmod -R a-w /opt/libre-canvas
ENV LLVM_BIN=/usr/lib/llvm-18/bin
USER 10001:10001
ENTRYPOINT ["python3", "containers/linux/entrypoint.py"]
CMD ["serve"]
