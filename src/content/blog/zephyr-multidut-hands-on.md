---
title: "Zephyr Multi-DUT: One Test, Two Boards, Endless Scenarios"
description: "A hands-on guide to multi-device hardware testing with Zephyr, Twister, and pytest."
pubDate: 2026-12-11
tags:
  - Zephyr
  - Testing
draft: false
---

_"Why do I need to know that if my agent can do that in 9 seconds?"_

Yes, fair question. But it is cool to understand what your agent gives you, isn't it? 

If your answer is _"yes, it is!"_, then welcome!

_"Do I need some specific hardware for the hands-on?"_

No, not really. I documented everything here, so even if you don't have the boards, after reading it, you will have a feeling that you did it yourself. 

If there are some boards on your table, they might be of use and we can run it on any upstream-supported board with the required USB capabilities.

I decided to take the boards I had on my table and the boards that do not require that many additional platform-specific steps to set up the environment.

The test applications are based on the USB shell sample. They are upstream, available and simple. 
Also, there we have explicit roles: Host and Device. 

The goal of the test is quite simple: use shell samples, wrap them in pytest, launch them through the
Twister harness, and verify the result.

## Hardware setup

My setup is two Freenove ESP32-S3-WROOM development boards, which are close analogues of the Espressif ESP32-S3-DevKitC-1 supported in-tree.

> **⚠️ Important:**
>
> Unlike the Freenove boards, the original Espressif ESP32-S3-DevKitC-1 does not provide VBUS power through its native USB connector in host mode.
>
> To use it as a USB host with a bus-powered device, a hardware modification is required to bypass the corresponding diode in the VBUS power path.
>
> Alternatively, you can connect a wired USB cable directly to the board pins (GPIO19 for D−, GPIO20 for D+ and GND), with an appropriate VBUS power supply.
>
> No hardware modifications are required for the Freenove boards in my setup.

Ah, and USB cables, indeed.

We connect the two boards together and the remaining ports to the PC/laptop.

> **⚠️ Important:**
> Make sure you are using the right ports. In my setup, the boards appear as `/dev/ttyACMx`.

![Two ESP32-S3 development boards](/blog/images/zephyr-multidut-hands-on/esp32-usb-setup.webp)

## Environment preparation

I created a separate repository to speed up the environment setup process and easily repeat the steps.

> 📌 [GitHub: Zephyr multi-DUT hands-on](https://github.com/roma-jam-lab/zephyr-multidut-hands-on)

But if you already have a pre-configured environment - sure, it might be used as well. 

We don't need a custom version of Zephyr as we can easily use upstream Zephyr as a west project.
I just pinned a recent commit from main.

Yes, we won't write a single line of embedded C code today, as the main focus is orchestrating the testing. 

Now, the interesting part: we need to describe our hardware setup to Twister. How? 

With a hardware map file! 

## Hardware map

If we have two boards connected to our PC/Laptop/self-hosted runner, we need to provide the information
about the boards and how to reach them. What to use to flash the firmware and communicate with each board.

```yaml
- connected: true
  id: /dev/ttyACM0
  serial: /dev/ttyACM0
  product: ESP32-S3
  platform: esp32s3_devkitc/esp32s3/procpu
  runner: esp32
  serial_baud: 115200
  flash_before: true
  fixtures:
    - usb_host

- connected: true
  id: /dev/ttyACM1
  serial: /dev/ttyACM1
  product: ESP32-S3
  platform: esp32s3_devkitc/esp32s3/procpu
  runner: esp32
  serial_baud: 115200
  flash_before: true
  fixtures:
    - usb_device
```

> 📌 **Example** [hardware-map.example.yaml](https://github.com/roma-jam-lab/zephyr-multidut-hands-on/blob/main/hardware/hardware-map.example.yaml)

## Multi-DUT test configuration

Now the test itself. What do we need to start? A name!

```yaml
tests:
  multidut.usb.enumeration:
```

Then we need to specify the platform on which our test can be executed:

```diff
tests:
  multidut.usb.enumeration:

+      platform_allow:
+      - esp32s3_devkitc/esp32s3/procpu 
```
In our case, our test is not an application. We use shell samples, so we don't need to build the test itself, but it requires existing applications. So, let's reflect that in our test description:

```diff
tests:
  multidut.usb.enumeration:

      platform_allow:
      - esp32s3_devkitc/esp32s3/procpu

+      build: false
+
+      required_applications:
+        - application: sample.usbh.shell
+          path: ${ZEPHYR_BASE}/samples/subsys/usb/shell
```

How exactly do we need to interact? With the pytest harness.
Let's provide the harness and the path to the Python file with the test logic.
We need to specify the fixture to select the correct board according to our hardware map file.

```diff
tests:
  multidut.usb.enumeration:

      platform_allow:
      - esp32s3_devkitc/esp32s3/procpu

      build: false

      required_applications:
        - application: sample.usbh.shell
          path: ${ZEPHYR_BASE}/samples/subsys/usb/shell

+      harness: pytest

+      harness_config:
+        fixture:
+          - usb_host

+        pytest_root:
+          - pytest/test_shell.py
```

What will be on the other side? A second DUT with the device role. 
Let's describe the application, path and fixture:

```diff
tests:
  multidut.usb.enumeration:

      platform_allow:
      - esp32s3_devkitc/esp32s3/procpu

      build: false

      required_applications:
        - application: sample.usbh.shell
          path: ${ZEPHYR_BASE}/samples/subsys/usb/shell

      harness: pytest

      harness_config:
        fixture:
          - usb_host

        pytest_root:
        - pytest/test_shell.py

+       required_devices:
+         - application: sample.usbd.shell
+           path: ${ZEPHYR_BASE}/samples/subsys/usb/shell
+           fixture:
+             - usb_device
```

So far, so good. We are ready and the final configuration looks like this:

```yaml
tests:
  multidut.usb.enumeration:

      platform_allow:
      - esp32s3_devkitc/esp32s3/procpu

      build: false

      required_applications:
        - application: sample.usbh.shell
          path: ${ZEPHYR_BASE}/samples/subsys/usb/shell

      harness: pytest

      harness_config:
        fixture:
          - usb_host
          
        pytest_root:
          - pytest/test_shell.py

        required_devices:
          - application: sample.usbd.shell
            path: ${ZEPHYR_BASE}/samples/subsys/usb/shell
            fixture:
              - usb_device
```

> 📌 **Example** [tests.yaml](https://github.com/roma-jam-lab/zephyr-multidut-hands-on/blob/main/tests/usb/enumeration/tests.yaml)

## The test itself

The definition is pretty easy. We can import Shell from the Twister harness:

```python
from twister_harness import Shell

def test_usb_enumeration(shells: list[Shell]):

    host, device = shells
```

Then, let's add shell commands for the host and device to enable USB-related logic: 

```diff
from twister_harness import Shell

def test_usb_enumeration(shells: list[Shell]):

    host, device = shells

+    device.exec_command("usbd defcfg")
+    host.exec_command("usbh init")
+    host.exec_command("usbh enable")
+    device.exec_command("usbd enable")
```

This is similar to running the commands manually.

Now, wait for the device to connect and retrieve the device descriptor:

> **Note:**
> We can use the hardcoded address `1` just to make the example simpler and easier to understand.

```diff
+import time
from twister_harness import Shell

def test_usb_enumeration(shells: list[Shell]):

    host, device = shells

    device.exec_command("usbd defcfg")
    host.exec_command("usbh init")
    host.exec_command("usbh enable")
    device.exec_command("usbd enable")
+    time.sleep(1)
+    host.exec_command("usbh device list")
+    host.exec_command("usbh device descriptor device 1")
```

So, this is pretty much it to get the device descriptor of the connected USB device with the default
configuration.

Now, add assertions and more advanced logic for waiting for the device.

I don't want to provide the full description here, because it is available in the repo.

> 📌 **Example** [test_shell.py](https://github.com/roma-jam-lab/zephyr-multidut-hands-on/blob/main/tests/usb/enumeration/pytest/test_shell.py)

## Run it

Now that we have provided all the descriptions for the hardware, test and pytest, we can run Twister.

From the hands-on folder:

```bash
west twister \
    -T tests/usb/enumeration \
    -s multidut.usb.enumeration \
    -p esp32s3_devkitc/esp32s3/procpu \
    --device-testing \
    --hardware-map hardware/hardware-map.example.yaml \
    --log-level debug \
    -j 1
```

Twister builds both applications, assigns both boards, flashes them and runs the Python test.

Here is the result we are looking for if you are using my hands-on example:

```text
DEBUG   - PYTEST: 2026-12-09 16:09:47 INFO: USB enumeration successful
DEBUG   - PYTEST: PASSED
DEBUG   - PYTEST: ------------------------------ live log teardown -------------------------------
DEBUG   - PYTEST: 2026-12-09 16:09:47 DEBUG: Closed serial connection for /dev/ttyACM0
DEBUG   - PYTEST: 2026-12-09 16:09:47 DEBUG: Closed serial connection for /dev/ttyACM1
DEBUG   - PYTEST: - generated xml file: /home/roman/workspace/Private/zephyr-multidut/zephyr-multidut-hands-on/twister-out/esp32s3_devkitc_esp32s3_procpu/zephyr_gnu/zephyr-multidut-hands-on/tests/usb/enumeration/multidut.usb.enumeration/report.xml -
DEBUG   - PYTEST: ============================== 1 passed in 7.94s ===============================
```

For the UHC DWC2 driver, I applied the same approach to avoid regressions.

But there I need to operate on the driver layer: just USBH helpers and direct driver calls to exclude the higher-level USB stack, so I created an application with `ZTEST()`. 

In such a case, we don't need to use the shell or shell commands and the test is an application itself, so the test YAML doesn't have a `build: false` parameter and pytest itself is way simpler: 

```python
from twister_harness import DeviceAdapter

def test_uhc_dwc2_loopback(unlaunched_duts: list[DeviceAdapter]):
    assert len(unlaunched_duts) == 2
  
    host, device = unlaunched_duts
  
    device.launch()
    host.launch()

    lines = host.readlines_until(
        regex=r"PROJECT EXECUTION (SUCCESSFUL|FAILED)",
        timeout=120,
    )

    assert any(
        "PROJECT EXECUTION SUCCESSFUL" in line
        for line in lines
    ), "uhc dwc2 loopback test failed"
```

## What's next?

Adapt the paths if you need, extend the test scenarios and cover as much as you need. Finally, loop with your agent.

I have chosen USB as my main area of interest at the moment, but the same approach might be used to test UART, SPI, I2C, GPIO, Bluetooth LE and many other things.

My idea behind this hands-on example is to highlight hardware-in-the-loop testing and show that it is not as difficult as it might seem.

It is already available in upstream Zephyr, thanks to the whole Twister support team.

My plan is to extend this hands-on repository with more examples, keeping them as simple as possible and reusing what is already available in Zephyr. 

So, put a star, pin it or just follow me.

## Useful links

- [Zephyr Project](https://github.com/zephyrproject-rtos/zephyr)
- [Zephyr Twister documentation](https://docs.zephyrproject.org/latest/develop/test/twister.html)
- [Multi-DUT hands-on examples](https://github.com/roma-jam-lab/zephyr-multidut-hands-on)
- [Freenove ESP32-S3-WROOM](https://store.freenove.com/products/fnk0085)