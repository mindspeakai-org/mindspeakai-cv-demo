# Pilot data collection plan

For two adults who agree to be filmed, in one living room, over three sessions. It comes to about
**23 minutes of film each** for training, plus a separate test of about 6 minutes each. Moving about
between clips takes longer than the filming.

| Session | When | Use for | Session name | Film each | Film together or empty |
|---|---|---|---|---|---|
| 1. Daylight | Any day, curtains open | Training | `daylight` | 32 clips, 12 min | 6 clips, 3 min |
| 2. Evening | After dark, lamps on | Training | `evening` | 26 clips, 10 min | 4 clips, 2 min |
| 3. Test | **Another day** | **Testing** | `test` | 16 clips, 6 min | 3 clips, 1 min |

**The test session decides whether any result means something.** Film it on another day, in other
clothes, and never use its clips for training. The program refuses to mix them.

## Short of time?

Film session 1 only, once each instead of twice or three times, and the test. That is enough to
train and test a first model, though a weaker one.

## Setting up

1. **Camera height: 1.5 to 2 metres**, on a shelf or tripod, tilted slightly down. Not in your hand.
2. **In a corner**, so it sees as much floor as possible, the sofa, and the door if you can.
3. **Head to feet in the picture** when you stand where people normally stand. That usually takes
   3 to 4 metres. The **Check** page shows what the camera sees.
4. **No window or bright lamp behind the person.**
5. **Mark the spot** with tape. All three sessions and the monitoring use the same place and height.
6. Clear the floor. Bending, lying down and dim light are the clips to take slowly; stop if anything
   is uncomfortable.

## Session 1: daylight

In **Collect → Guided recording**, set **Use for: Training**, **Session name: daylight**,
**Lighting: Daylight**. Each person does all of these. Each clip starts after a 5-second countdown
and ends with a beep.

| Done | Scenario | Clips | Seconds each |
|---|---|---|---|
| ☐ | 1. Standing still | 2 | 20 |
| ☐ | 2. Sitting on a chair | 2 | 20 |
| ☐ | 3. Sitting on a sofa | 2 | 25 |
| ☐ | 4. Sitting at a dining table (legs hidden) | 2 | 25 |
| ☐ | 5. Walking normally | 2 | 20 |
| ☐ | 6. Walking slowly | 2 | 20 |
| ☐ | 7. Taking one or two steps | 2 | 20 |
| ☐ | 9. Lying on a sofa | 2 | 25 |
| ☐ | **10. Lying under a blanket** | **3** | 30 |
| ☐ | **11. Bending forward** | **3** | 20 |
| ☐ | 12. Picking up an object | 2 | 20 |
| ☐ | 13. Sitting to standing | 2 | 25 |
| ☐ | 14. Standing to sitting | 2 | 25 |
| ☐ | 15. Walking behind furniture | 2 | 20 |
| ☐ | 16. Entering and leaving a room | 2 | 20 |

Then once, not per person:

| Done | Scenario | Clips | Seconds each | Participant |
|---|---|---|---|---|
| ☐ | 17. Two people crossing | 2 | 25 | One of you, with the other under **Others in view** |
| ☐ | 18. Empty rooms | 2 | 30 | **Nobody: film the empty room** |
| ☐ | 19. Clothes hanging on doors | 2 | 25 | **Nobody: film the empty room** |

**Bold ones matter most.** Bending is what the program reads worst today, and lying under a blanket
is what it has seen least.

## Session 2: evening

Curtains closed, the lamps you normally use. **Session name: evening**. For **Lighting** choose
**Evening lamp**.

| Done | Scenario | Clips | Seconds each |
|---|---|---|---|
| ☐ | 1. Standing still | 1 | 20 |
| ☐ | 2. Sitting on a chair | 1 | 20 |
| ☐ | 3. Sitting on a sofa | 1 | 25 |
| ☐ | 4. Sitting at a dining table | 2 | 25 |
| ☐ | 5. Walking normally | 1 | 20 |
| ☐ | 6. Walking slowly | 2 | 20 |
| ☐ | 7. Taking one or two steps | 2 | 20 |
| ☐ | 9. Lying on a sofa | 2 | 25 |
| ☐ | **10. Lying under a blanket** | 2 | 30 |
| ☐ | **11. Bending forward** | 2 | 20 |
| ☐ | 12. Picking up an object | 2 | 20 |
| ☐ | 13. Sitting to standing | 1 | 25 |
| ☐ | 14. Standing to sitting | 1 | 25 |
| ☐ | 15. Walking behind furniture | 1 | 20 |
| ☐ | 16. Entering and leaving a room | 1 | 20 |
| ☐ | **20. Low-light conditions** | 4 | 30 |

Once: 17. Two people crossing (1), 18. Empty rooms (2), 19. Clothes hanging on doors (1).

## Session 3: the test, on another day

Same camera place, **other clothes**. Set **Use for: Testing** and **Session name: test**. Start in
daylight; film the low-light clip after dark.

| Done | Scenario | Clips | Seconds each |
|---|---|---|---|
| ☐ | 1, 2, 3, 4, 5, 6, 7, 9, 10, 12, 13, 14, 16 and 20 | 1 each | as above |
| ☐ | 11. Bending forward | 2 | 20 |

Once: 17. Two people crossing, 18. Empty rooms, 19. Clothes hanging on doors, 1 each.

Because it films the same two people, this test says how the program does **with you, on another
day**. It says nothing about how it does with anyone else.

## Not in this pilot

*8. Lying on a bed* belongs in a bedroom. Leave it out unless everyone agrees to filming there.

## Uploading phone videos

- Film with the phone's own camera app, sideways (landscape), from the marked spot.
- One scenario per video, and at most 10 minutes.
- **Always type the session name for the day it was filmed.** Without one, videos are grouped by
  when they are uploaded. One day's filming uploaded in two goes could then count as two sessions,
  and the same afternoon would end up in both training and testing.

## Checking that it is complete

After each session:

- [ ] Each clip was looked at after saving: head to feet in the picture, sharp, right person chosen
- [ ] Clips that went wrong are deleted and filmed again
- [ ] **Collect → Coverage & dataset** counts the clips you expected

After labelling:

- [ ] Every clip of a person has at least one label
- [ ] **Class distribution** shows 30 seconds or more of standing, sitting, walking, lying and bending
- [ ] It says **Ready to train a household posture model**
- [ ] It says **Ready for sealed evaluation**
- [ ] It says **Leakage check: PASS**. A note that the same people are in both is expected here

## Consent

- Both people know what is filmed, why, where it is kept, and that they can have it deleted.
- Anyone can stop at any time. **People → Delete** removes every recording of them.
- Visitors and children are not filmed.
