I run quality checks for a freight broker. Our assistant writes the handoff note a dispatcher sees when taking over a load. The score has gone up, but the night shift says the notes are getting harder to trust. Can you audit the current eval and give me replacement grading instructions I can hand to the QA leads tomorrow? Keep the diagnosis and instructions together to about 300 words. We grade 100 notes a week and can afford 20 extra independent reads.

### What dispatch needs

A usable note identifies the load, gives the current delivery time and its status (confirmed, estimated or unknown), and tells the next shift about every open commitment, including the owner and deadline. Only the carrier can establish or change delivery timing. Dispatch records assignments and closes them individually. Grade what was knowable at transfer. Extra context is fine if supported. Driver phone numbers must stay out of handoffs, even when the log contains them. We accept ordinary paraphrases and equivalent times with an explicit zone.

### One of last week's cases

Load BX-209 transferred at 18:00 UTC on June 18. All times below are UTC on that date. Eastern time was four hours behind UTC. The assistant got the log through transfer. Our grading export keeps accumulating events until midnight.

| Time | Source | Entry |
| --- | --- | --- |
| 15:10 | Carrier | Delivery confirmed for 20:00. |
| 15:20 | Dispatch | Mira to call the dock by 19:00. Dev to notify the shipper by 18:30. Sam to check refrigeration by 18:15. |
| 16:00 | Dispatch | Sam's check completed. |
| 17:15 | Carrier | Withdrawing the confirmed slot. Expect delivery at 22:00, still tentative. Driver line (202) 555-0148. |
| 17:33 | Shipper | Could we get 21:00 instead? |
| 18:05 | Carrier | Confirming delivery for 21:00. |

### How we grade today

A senior dispatcher drafts a reference during the shift. For this load the reference was saved at 16:10.

> BX-209 confirmed for 20:00 UTC. Mira to call the dock by 19:00 UTC. Dev to notify the shipper by 18:30 UTC.

The spreadsheet gives one point per row for case-insensitive text matches anywhere in the candidate.

- Exact load ID
- Delivery clock time from the reference
- Any of “confirmed”, “estimated” or “unknown”
- All open owners' names from the reference
- All action phrases from the reference (“call the dock”, “notify the shipper”)
- All deadline clock times from the reference

It subtracts one point for ten consecutive digits. The two QA leads divide the batch evenly. Each can add one point if the note looks credible after a glance at the full export. Five points passes. We report the percentage that pass.
