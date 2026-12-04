---
title: "Multi-DUT Testing with Zephyr: First step"
description: "My experience with hardware-in-the-loop multiple device testing."
pubDate: 2026-12-04
tags:
  - Zephyr
  - Testing
draft: false
---

Once I decided to develop the UHC driver and push it upstream to the Zephyr,
I knew that it is a long run and there will be a moment, when the CI testing is required. 

From the beginning, I had a simple small smoke-testing based on two self-hosted runners
to provide at least the minimal verification and regression safety.

Later, I have added the loopback device, that might be fully controlled myself.

Now, I reach the moment, when I accomplish the local run of simple Multi-DUT
test for Interrupt transfers. 

I have two development boards connected to each other and to my laptop.

Here I made a nice photo of them together and the Zephyr Badge, obtained from 
the recent Open Source Summit 2026:

![Two Zephyr development boards](/blog/images/zephyr-multidut-first-step/test_setup.jpeg)

As usually, I prefer to draw everything with a hand. It looks much cooler and
helps to understand things better:

![Architectural diagram](/blog/images/zephyr-multidut-first-step/arch_diag.png)

I have a proof-of-concept now, that I will extend soon with CI run, adapt my
both self-hosted runners to test .... almost everything I need. 

Here is the most expected and promising result for now:

![Zephyr Twister test results](/blog/images/zephyr-multidut-first-step/test_result.png)

## What's next?

I finish the setup, verify everything on the real hardware, rewrite tests to
make them more autonomous and extend the coverage.

I'll share the insights, when it's done.

