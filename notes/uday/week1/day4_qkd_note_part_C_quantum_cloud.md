# QKD note part C: quantum-cloud access (IBM Quantum as the example)

Owner: Uday. Figures are as of the access date; IBM changes plans, prices and processors, so re-check before the report is frozen.

| Fact | Value | Source | Access date |
|---|---|---|---|
| Plans offered | Open (free), Pay-As-You-Go, Flex, Premium, On-Prem (dedicated system) | IBM Quantum products and services page, https://www.ibm.com/quantum/pricing | 12 Dec 2026 |
| Open Plan allowance | About 10 min of QPU time per 28-day rolling window (docs); the pricing page words it as per month | IBM Quantum Platform docs, Plans overview, https://quantum.cloud.ibm.com/docs/guides/plans-overview; pricing page above | 12 Dec 2026 |
| Open Plan region | Open instances can be created only in the us-east region | Plans overview (same URL) | 12 Dec 2026 |
| Pay-As-You-Go | Billed per second of use; starts at $96 USD per minute | Pricing page | 12 Dec 2026 |
| Flex Plan | Starts at $72 USD per minute; minimum purchase 400 minutes; sign-up by contacting IBM | Pricing page; Plans overview | 12 Dec 2026 |
| Premium Plan | Starts at $48 USD per minute; minimum purchase 5,200 minutes | Pricing page | 12 Dec 2026 |
| Instances | Each plan in each region needs its own instance; work on paid plans costs money or uses up the purchased minutes | IBM Quantum Platform docs, Instances, https://quantum.cloud.ibm.com/docs/ibm-quantum-platform/instances | 12 Dec 2026 |
| Queue policy | Fair-share across instances, based on allocated time and usage in a 28-day rolling window; jobs may finish in a different order than they were submitted | Fair-share scheduler, https://quantum.cloud.ibm.com/docs/guides/fair-share-scheduler | 12 Dec 2026 |
| Start-time guarantee | None: IBM says the execution time is generally impossible to guarantee, and the wait estimate can vary, sometimes dramatically | Fair-share scheduler (same URL) | 12 Dec 2026 |
| Maximum job length | Service limit of three hours of QPU time per job | Maximum execution time, https://quantum.cloud.ibm.com/docs/en/ibm-quantum-compute/max-execution-time | 12 Dec 2026 |
| Typical queue wait in minutes or hours | source nahi mila (IBM shows only a live estimate per job) | - | 12 Dec 2026 |
| Qubits per processor | Eagle 127, Heron r1 133, Heron r2 and r3 156, Nighthawk 120 programmable qubits | IBM Quantum hardware page, https://www.ibm.com/quantum-computing/technology/systems/; Processor types, https://quantum.cloud.ibm.com/docs/guides/processor-types | 12 Dec 2026 |
| Circuit size | The pricing page advertises 100+ qubit processors capable of five thousand gates | Pricing page | 12 Dec 2026 |
| Shots per run | A 2022 study reports an 8,192-shot limit per run on IBM processors at that time; current limit: source nahi mila | Ranu, Prabhakar, Mandayam, arXiv:2210.05297, https://arxiv.org/pdf/2210.05297 | 12 Dec 2026 |
| What a job returns | Measured bitstrings per classical register, i.e. classical data | Sampler inputs and outputs, https://quantum.cloud.ibm.com/docs/en/ibm-quantum-compute/sampler-input-output | 12 Dec 2026 |
| What BB84 needs | The sender transmits single photons to the receiver, who measures them | Ranu et al., Section 2.4 (same arXiv link) | 12 Dec 2026 |
| Real QKD links | Reported over thousands of km (free space), hundreds of km (fibre) and tens of metres (underwater), as cited by Ranu et al. (secondary source) | Ranu et al., Introduction | 12 Dec 2026 |
| BB84 runs on IBM hardware | Receiver sits at the same physical qubit as the sender; the channel is mimicked by idle gates | Ranu et al., Section 5.2 | 12 Dec 2026 |
| Another IBM BB84 demonstration | BB84 and SARG04 implemented on IBM Quantum Experience (Ghosh, Mishra, Behera, Panigrahi, submitted 25 Sep 2021) | arXiv:2110.00308, https://arxiv.org/abs/2110.00308v1 | 12 Dec 2026 |
| IBM service that delivers qubits between two separate users | source nahi mila | - | 12 Dec 2026 |

Cloud access to a quantum computer is a remote compute service. A user submits circuits through a plan-bound instance, waits in a fair-share queue with no guaranteed start time, and receives measured bitstrings. Free access is small (about 10 minutes per 28 days) and paid access is billed per minute, with contract minimums for Flex and Premium. The processors (120 to 156 qubits) are large enough for BB84-sized circuits, so qubit count is not the obstacle. The obstacle is that BB84 needs a quantum channel carrying photons between two separate parties, while cloud access returns only classical results. The published BB84 runs on IBM hardware that we found place the sender and receiver on one device and mimic the channel, so they study protocol behaviour and noise, not key exchange between two sites. (Our inference: any key produced this way would also pass through the provider's service.) Quantum cloud is therefore not a way to run key exchange for our tool, whereas ML-KEM runs locally in software with no queue and no per-minute cost.