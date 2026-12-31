# The mirrored mautrix-whatsapp image with its binary rebuilt from the same
# upstream commit plus the patches in this directory. Everything else is upstream's.
ARG BASE
FROM --platform=$BUILDPLATFORM ${BASE} AS upstream

FROM --platform=$BUILDPLATFORM docker.io/tonistiigi/xx:1.10.0@sha256:40fe21f44bb8cddf1eb1226db190d0a984118f62ee02a91b77d99448d28264a6 AS xx

FROM --platform=$BUILDPLATFORM docker.io/library/golang:1-alpine AS build
COPY --from=xx / /
RUN apk add --no-cache clang lld git musl-dev gcc
COPY --from=upstream /usr/bin/mautrix-whatsapp /upstream
WORKDIR /src
# The binary names the commit it was built from.
RUN set -eu; \
    commit="$(go version -m /upstream | sed -n 's/.*vcs\.revision=//p')"; \
    test -n "$commit"; \
    git init -q .; \
    git fetch -q --depth 1 https://github.com/mautrix/whatsapp.git "$commit"; \
    git checkout -q FETCH_HEAD
COPY *.patch /patches/
# The DM title hook belongs to bridgev2, vendored from the upstream lockfile.
RUN go mod vendor && git apply --verbose /patches/*.patch
# Upstream declares Go 1.26 but uses encoding/json/v2. Omit only the
# stdversion check on that dependency when running the new bridge tests.
RUN go test -tags goolm -vet=atomic,bools,buildtag,directive,errorsas,ifaceassert,nilfunc,printf,stringintconv,tests maunium.net/go/mautrix/bridgev2
RUN go test -tags goolm ./pkg/connector ./pkg/msgconv
ARG TARGETPLATFORM
RUN xx-apk add --no-cache gcc musl-dev
# The same options as upstream's build (go version -m shows them).
RUN set -eu; \
    mautrix="$(go list -m -f '{{.Version}}' maunium.net/go/mautrix)"; \
    CGO_ENABLED=1 xx-go build -tags goolm -o /mautrix-whatsapp -ldflags "-s -w -linkmode external -extldflags -static \
      -X main.Commit=$(git rev-parse HEAD) -X main.BuildTime=$(date -u +%Y-%m-%dT%H:%M:%SZ) \
      -X maunium.net/go/mautrix.GoModVersion=$mautrix" ./cmd/mautrix-whatsapp; \
    xx-verify --static /mautrix-whatsapp

FROM ${BASE}
COPY --from=build /mautrix-whatsapp /usr/bin/mautrix-whatsapp
