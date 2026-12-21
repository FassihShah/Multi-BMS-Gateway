# Smart Logics gateway minimum deployment cost

Project: Smart Logics Multi-BMS Communication Gateway  
Complexity: Advanced  
Status: Approved  
Version: 0.3  
Owner: Smart Logics project owner (inventory and procurement), technical lead (qualification)  
Last updated: 2026-12-21  
Based on: [V1 delivery plan](../phases.md), [approved scope](../PRD.md) and [deployment and recovery requirements](../operations.md).

The Smart Logics project owner approved this edge gateway budget with the complete V1 plan on 2026-12-21. Actual purchases depend on inventory, equipment qualification and landed prices.

## Start at zero equipment spend

Run M0 on the existing development laptop. Two synthetic batteries, a simulated inverter, the local API and local storage require **$0 in new equipment and $0 in cloud subscriptions**. Use the same machine for authorized replay. Defer buying a Pi or CAN hardware until a physical test has verified prerequisites and the team has checked its inventory.

For a physical prototype, choose the lowest **landed** cost among suitable items already owned, available on loan or available to purchase. The equipment budget covers the edge gateway and required accessories. The bench supplies the battery and inverter.

## Edge gateway parts for one physical prototype

Each row is quantity one. Prices are public USD references checked on 21 December 2026. Count a part only if a suitable one is missing.

| Gateway part | Purpose and qualification | Price |
| --- | --- | ---: |
| Raspberry Pi 4 Model B, 1 GB | Runs the gateway, local API and diagnostics. Verify memory and timing under the intended load. [CanaKit board listing](https://www.canakit.com/raspberry-pi-4.html?cid=usd&src=raspberrypi) | $38.15 |
| Dual-channel isolated CAN HAT, SKU 17912 | Provides the two CAN channels. Confirm the required isolation between buses for the test arrangement. [Waveshare HAT listing](https://www.waveshare.com/2-ch-can-hat.htm) | $21.99 |
| Pi 4 USB-C power supply | Powers the host. Match the local plug and approved power arrangement. [Official Pi supply at Adafruit](https://www.adafruit.com/product/4298) | $8.74 |
| 32 GB microSD card | Holds the OS, application and bounded local event store. Verify write endurance for the measured workload. [PiShop storage listings](https://www.pishop.us/product-category/raspberry-pi/sd-cards/?page=2) | $14.95 |
| HighPi case for Pi 4 | Houses the host and expansion board. Check this HAT’s connector clearance, cable access and cooling before purchase. [PiShop case listing](https://www.pishop.us/product/highpi-raspberry-pi-case-for-pi4-white/) | $9.95 |
| **Five-part gateway subtotal** | **If all five items are missing and the candidates qualify** | **$93.78** |

## Physical gateway purchase scenarios

These are alternative scenarios for one prototype. The dollar figures are public **USD component prices** checked on 21 December 2026. The physical total depends on which items are already available and approved.

| What Smart Logics already has or can borrow at no charge | Purchases to price | Illustrative parts subtotal |
| --- | --- | ---: |
| Complete approved gateway and bench | None | **$0** |
| Suitable Pi 4B, power, storage, enclosure and bench. Only the CAN interfaces are missing. | One candidate dual-channel HAT | **$21.99** |
| Power, storage, enclosure and bench. The host and CAN interfaces are missing. | One candidate Pi 4B 1 GB board at $38.15 plus the HAT at $21.99 | **$60.14** |
| Approved bench available, all five gateway parts missing | One of each item above | **$93.78** before freight, taxes and model-specific accessories |

## Conditional bench items

Reuse the bench’s approved communication leads, protection, instrumentation and independent analyzer. During TASK-005, obtain a local quote for any missing model-specific lead or protection item once the exact equipment and test procedure are known. If the proposed HAT fails isolation review, replace its price with a quote for two suitable independent interfaces.

If an approved test requires independent traffic capture and no suitable analyzer can be borrowed, a dual-channel USB CAN analyzer is listed at **$79.99**. Confirm passive observation suitability before selection. This is a shared bench purchase, counted once and excluded from the gateway subtotal. An RS-485 adapter has no purchase line unless an approved diagnostic profile actually needs it. [Waveshare analyzer listing](https://www.waveshare.com/product/usb-can-b.htm)

## Operating cost

| Item | Lowest-cost deployment assumption |
| --- | --- |
| Software, hosting and network | Local gateway, SQLite, dashboard and existing local network. Required paid hosting or subscription: **$0/month**. |
| Evidence and recovery | Reuse approved independent backup storage with free capacity. For the illustrative workload of 2,000 redacted events/day at 0.5 KiB each over 30 days, allow about 59 MiB per copy including estimated database overhead, plus working space. Keep the restore check in the release procedure. Add the local price of suitable media only if needed. |
| Electricity | Run the bench for the test window. Incremental electricity cost = measured extra watts ÷ 1,000 × operating hours × local tariff per kWh. At an illustrative 8 W, a 40-hour bench window uses 0.32 kWh; a continuously powered 30-day month uses 5.76 kWh. Neither is a measured draw. |

**First-year cash outlay** = landed cost of missing approved equipment + actual rentals or access fees + incremental electricity + any additional backup media. Count each shared asset once. The equipment inventory, measured draw, operating hours and local tariff determine the final amount.
