# R67 bounded admission: startup identity-reader code

R66 delivered source/section-layout changes and actual nine destination jobs is verified progress (manifest e3353091e572d32f8a0d13571cd3add5169e06dd465daae91c26b9299b2571c4; receipt4d67318c1a966a66c8fdb78b123200667896bd2d46dd986c25d32b32de298ef4).

The next goal-aligned gap is the code dependency at18CAA in the retained ordered startup chain922E→8E82→19736→18CAA. High-incoming command-only bodies are not selected. The old scoped exclusions remain for all other code and opaque payloads. This scope admits only the complete executable control-flow body rooted18CAA, capped to256 original bytes and128 original instructions; stop on a boundary conflict or a transfer outside this body, retaining external calls as unknown. Read canonical metadata first to establish exact coverage, then hash/compare only the admitted raw code and fresh disassembly.

Purpose: determine and reproduce existing identity-reader semantics as needed by startup, without bypassing any identity/authentication/firmware validation or manufacturing a successful result. Numeric MMIO/ROM/UID address operands are code facts, not physical compatibility proof. No actual UID contents, calibration/secret/license data, initialized payload, version object1A7A0, ROM contents, code935C/9312/9298 or any other protected body is admitted. No downstream expansion merely because a call is present.

All work stays local/offline. No target execution/emulation, BLE/CAN/UART/SPI/Flash/hardware actions, network, uploads, credentials or fake providers. No final executable/BIN or flashing claim. A safety or evidence boundary encountered inside the body remains a reported unknown; do not weaken checks or fill it to close the link.

