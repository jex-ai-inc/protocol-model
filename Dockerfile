FROM ubuntu:24.04@sha256:562111b88caa79c71391c0c4d3c2114a7d5c35915c20561fd893cb1e07929e6b

RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends ca-certificates curl libgmp10 python3 unzip zlib1g \
    && rm -rf /var/lib/apt/lists/*

RUN curl -fsSL -o /tmp/tamarin.tar.gz https://github.com/tamarin-prover/tamarin-prover/releases/download/1.12.0/tamarin-prover-1.12.0-linux64-ubuntu.tar.gz \
    && curl -fsSL -o /tmp/maude.zip https://github.com/maude-lang/Maude/releases/download/Maude3.5.1/Maude-3.5.1-linux-x86_64.zip \
    && printf '%s\n' \
        '201be06f469e47cff554df6ca93db8366fc2c69d70c61fcbd1370a1074b469c6  /tmp/tamarin.tar.gz' \
        '72ed1ca87e3b3d0dfc6ee1436baf154bf04c45ff97d521bec040c5e8dfc8f92c  /tmp/maude.zip' \
        > /tmp/provers.sha256 \
    && sha256sum -c /tmp/provers.sha256 \
    && tar -xzf /tmp/tamarin.tar.gz -C /usr/local/bin tamarin-prover \
    && unzip -q /tmp/maude.zip -d /opt/maude \
    && rm /tmp/tamarin.tar.gz /tmp/maude.zip /tmp/provers.sha256

ENV PATH=/opt/maude:$PATH
WORKDIR /model
COPY verify.py .
COPY models/ models/
USER 65534
ENTRYPOINT ["python3", "/model/verify.py"]
