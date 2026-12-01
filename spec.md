# Crane Operator

## Purpose
Run a tower crane with the keyboard. Pick up loads from the staging area and deliver them to target locations on a building under construction before time runs out, earning points without tipping the crane.

## Application Platform
- Build the game as a Python desktop application using Tkinter.
- Use a single Tkinter window for the game. Do not require a web browser, web server, or HTML, CSS, or JavaScript runtime.
- Draw the crane, loads, targets, building, truck, and animated effects on a Tkinter Canvas. Use Tkinter widgets for the timer, score, load chart, status and warning messages, and start/game-over screens.
- Run gameplay updates and animation through Tkinter's event loop; do not block the interface with a long-running loop or sleep.
- Bind the specified keyboard controls to the game window and keep keyboard input available during play.

## Gameplay
- The player repeatedly picks up a load, moves it to its target location, and sets it down.
- Press the spacebar to attach a load only when the hook is inside the small rectangle on top of the load.
- Press the spacebar to detach the load at any time.
- A load is delivered successfully when it is detached over the matching target and the bottom of the load is aligned with the top of the target, with a small margin of error.
- Any weight can be delivered to any open target.
- An unsuccessful drop restores the load to its original position on the staging platform.
- Dropping a load incorrectly resets the consecutive-delivery multiplier.
- The game ends if the crane tips over.
- When every load is delivered, generate a new round with different load counts, randomized staging loads, randomized targets, and a randomized building/crane height.
- Each new target layout must assign every load a capacity-feasible target.
- Each round includes one optional 5,000 lb bonus load riding on a moving truck.
- If the bonus truck exits the right side of the screen, it is unavailable for the rest of that round.

## Inputs
- The horizontal arrow keys extend or retract the trolley on the load arm.
- The vertical arrow keys move the crane cable and hook up and down.
- The spacebar attaches or detaches a load.

## Calculations
- The arm has a minimum radius of 50 feet from the mast and a maximum of 150 feet from the mast.
- Loads have different weights and each load has a target location.
- The crane must follow this load chart, which will also be shown on screen

Radius (ft)	Capacity (lb)
50	20,000
75	13,000
100	9,000
125	7,000
150	5,500
- Use the data in the load chart to interpolate the capacity at different radii.
- Trying to lift a load whose weight exceeds the crane's capacity at the current radius tips the crane and ends the game.
- Score depends on delivery time and load weight.
- Successful consecutive deliveries increase the score with a multiplier.
- The timer starts at 2:00 and ends the game at 0:00.
- A successful delivery earns weight points plus a remaining-time bonus.
- The consecutive-delivery multiplier is 1.25x for the second delivery, 1.50x for the third, and continues in 0.25 increments.
 
## Outputs
- The crane needs to move in real time according to the player's inputs.
- A warning should appear when the load reaches 90% of capacity at the current radius.
- A dramatic tip-over should appear when the crane exceeds its capacity.
- Timer and score should be shown on screen.

## Features 
- After all the loads are delivered OR when all the targets are matched, a new round starts with different loads and targets. The building changes too.
- There is a bonus load that is on a moving truck that the player can grab during each round. 
- The first round includes an optional, skippable guide that teaches trolley and hook controls, load pickup, capacity warnings, and delivery alignment.
- The guide updates after the first pickup and delivery, remains available while the player completes the rest of Round 1, and is hidden for subsequent rounds. Restarting a game starts the guide again.
- Show the crane load chart as a live capacity-versus-radius graph, with the current radius/capacity marked on the curve.
- When carrying a load, graph its weight and the 90%-capacity threshold, and highlight the warning range. The current-radius marker distinguishes safe, warning, and overload states.
- Show pounds (`lb`) explicitly for every weight in the load-weight legend.

## Look and feel
- An 8-bit style with bright, semi-realistic colors 



## Validation
- Load-chart calculation checks:
  - 100 ft radius: 9,000 lb capacity.
  - 110 ft radius: 8,200 lb interpolated capacity.
  - 90 ft radius: 10,600 lb interpolated capacity.
  - Capacities clamp to 20,000 lb at or below 50 ft and 5,500 lb at or above 150 ft.
- Capacity thresholds, using linear interpolation:
  - 18,000 lb: maximum safe radius is approximately 57.14 ft; at integer radii, 57 ft is safe and 58 ft overloads. The 90% warning begins at 50 ft.
  - 14,000 lb: maximum safe radius is approximately 71.43 ft; at integer radii, 71 ft is safe and 72 ft overloads. The 90% warning begins at 66 ft.
  - 12,000 lb: maximum safe radius is approximately 81.25 ft; at integer radii, 81 ft is safe and 82 ft overloads. The 90% warning begins at 74 ft.
- Automated checks:
  - Run `python3 -m unittest -v test_crane_operator.py`. Verify interpolation/clamping, that 100 generated rounds assign each load a capacity-feasible target, first-round tutorial transitions, and that graph points/marker coordinates track the load chart, radius, and load safety. The graph UI test may be skipped if Tk cannot open a display.
  - Run `python3 -m py_compile crane_operator.py test_crane_operator.py` and verify both Python files compile.
- Manual desktop checks:
  - Run `python3 crane_operator.py`. Verify the start screen appears and the timer starts at 2:00 after starting.
  - Verify the graph plots radius from 50 to 150 ft and capacity from 0 to 20,000 lb, with the load-chart curve passing through every listed chart point. Move the trolley and confirm the current-radius marker follows it.
  - Verify each entry in the load-weight legend includes the `lb` unit.
  - Attach a load and verify its weight and 90%-capacity threshold appear on the graph, the warning range is highlighted, and the marker color agrees with the sidebar warning/overload state. Detach it and verify the load-specific lines and highlight clear.
  - Verify the first-round guide explains trolley/hook movement and pickup, updates after attaching and delivering the first load, and remains until Round 1 ends. Skip it and verify it stays hidden for that run; restart and verify it appears again.
  - Verify arrow keys move the trolley and hook; Space attaches a load only at its pickup point.
  - Drop a load incorrectly. Verify it returns to staging and resets the delivery streak.
  - Deliver a load successfully. Verify score and streak update; complete a round and verify the next round starts with a new load/target layout and building height.
  - Test the capacity thresholds above with the matching load weights. Verify the 90% warning appears at the listed warning radius and the game ends after exceeding capacity.
  - Verify P or Esc pauses and resumes gameplay, and that the bonus load moves with its truck and becomes unavailable after the truck leaves the screen.

## Out of scope
- no free play/practice
- crane customization 
