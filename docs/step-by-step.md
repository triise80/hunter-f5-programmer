# Step by step, no experience needed

This guide takes you from nothing to a programmed Hunter F5. You do not need to know anything about Python or Arduino. Set aside about an
hour the first time.

**You need**

- a Hunter F5 with a charged battery
- a computer with Windows, macOS or Linux
- an Arduino Uno R3 and its USB cable
- a 3.5 mm stereo plug with screw terminals, the kind with three terminals
- two jumper wires

## 1. Download this program

1. Open [the front page of this project](https://github.com/triise80/hunter-f5-programmer).
2. Press the green **Code** button, and then **Download ZIP**.
3. Unpack the file. On Windows, right-click it and choose **Extract All**. On a Mac, double-click it.
4. Move the new folder `hunter-f5-programmer-main` to a place where you will find it again, such as Documents.

On Windows, do not skip the unpacking. The program cannot start from inside the ZIP file.

## 2. Install Python

Python is the free tool that runs the program. You install it once and never have to open it.

- **Windows:** go to [python.org/downloads](https://www.python.org/downloads/), press the yellow button, open the file you downloaded and
  press **Install**.
- **Mac:** go to [python.org/downloads](https://www.python.org/downloads/), press the yellow button, open the file you downloaded and press
  **Continue** until it is done.
- **Linux:** you already have it. On Ubuntu and Debian, also run `sudo apt install python3-venv`.

## 3. Prepare the Uno

The Uno needs a small program of its own to work as a cable. You do this once.

1. Download and install the [Arduino IDE](https://www.arduino.cc/en/software).
2. Connect the Uno to the computer with the USB cable.
3. In the downloaded folder, open `arduino`, then `radio-cable`, and double-click **radio-cable.ino**.
4. At the top of the window, open **Select Board** and choose **Arduino Uno**. If the IDE offers to install something for the board, say yes.
5. Press the round button with an arrow (→), and wait until it says “Done uploading”.
6. Close the Arduino IDE. If it stays open, it can block the cable.

## 4. Connect the two wires

The plug has three metal parts: the **tip** at the end, the **ring** in the middle, and the **sleeve** closest to the handle.

![Wiring diagram](wiring.svg)

1. Put one wire between **A2** on the Uno and the terminal for the **ring**. It is often marked R.
2. Put the other wire between **GND** on the Uno and the terminal for the **sleeve**. It is often marked with ⏚, S or G.
3. Do not connect anything to the **tip**, often marked L or T.

Not sure which terminal is which? Set a multimeter to the setting that beeps, hold one probe on the metal part of the plug and try the
terminals with the other until it beeps.

Do not put the plug into the radio yet.

## 5. Start the program

You need the internet the first time, because it downloads one small helper.

**Windows**

1. Open the folder and double-click **start** (or `start.bat`).
2. If a blue box says “Windows protected your PC”, press **More info** and then **Run anyway**.
3. The first time, Python may ask whether to change your PATH. Either answer is fine.

**Mac**

1. Open **Terminal**: press ⌘ and space, type `terminal` and press Enter.
2. Type `sh` and a space. Do not press Enter yet.
3. Drag the file **start.sh** from the folder into the Terminal window. Now press Enter.

**Linux**

1. Open a terminal in the folder and run `./start.sh`.

A black or white window with text appears, and the program opens in your browser. **Leave the text window open.** It is the engine,
and the page in the browser is the dashboard. Nothing is sent to the internet.

## 6. Read the radio

1. Check that the Uno is connected to the computer.
2. Push the 3.5 mm plug all the way into the **larger** of the two sockets on the radio. **Leave the small 2.5 mm socket empty**, because
   a plug there can make the radio transmit.
3. Turn the radio on.
4. Press **Read from radio**, and wait until the channels appear. It takes less than a minute.

**Read from radio** also saves a backup, so you can always go back. Nothing in the radio changes until you press **Write to radio**
and confirm.

## 7. Change the channels

- **Add a ready-made list:** pick one under **Channel list** and press **Add these channels**.
- **Add one channel:** press **Add channel** at the bottom, and fill in the name and the frequency.
- **Change something:** click on it and type.
- **Remove a channel:** press **Remove** on its line.

Leave the tones empty unless you know that the others in your group use one. If you set a receive tone, you will not hear radios that do
not send it.

Only transmit on channels you are allowed to use. The rules are different for each list, and are in [channels.md](channels.md).

## 8. Write to the radio

1. Press **Write to radio**, check the summary, and confirm.
2. Wait until it says “Done”. It takes a minute or two. Do not touch the plug or the radio while it works.
3. Turn the radio off, take out the plug, and turn it on again.

To quit, close the browser page and then the text window.

## Next time

Python and the program are already in place. Plug in the cable, start the program and press **Read from radio**.

## If something does not work

| What you see | What to do |
|---|---|
| “No cable found” | Try another USB port, and check that the USB cable is not only for charging. Press **Search again** |
| Several cables in the list | Choose the one that says Arduino or USB Serial |
| “The radio did not answer” | Turn the radio off and on, and push the plug all the way in. Check that A2 goes to the ring and GND to the sleeve |
| “Lost contact with the cable” | Close the Arduino IDE. Unplug the USB cable, plug it in and try again |
| Something went wrong while writing | Turn the radio off and on. Choose the newest file under **Backup**, press **Open backup**, and then **Write to radio** |
| “The program is not answering” | The text window was closed. Start the program again, and use the new browser page |
| Windows: “Something is missing” | Check the internet connection. Then install Python again (step 2), restart the computer and try once more |
| Mac: a box about “command line developer tools” | Press **Cancel**, install Python (step 2), and start again in a new Terminal window |
| Mac: “command not found” | Close Terminal, open it again and repeat step 5. Remember the space after `sh` |
| Linux: “Permission denied” | Run `sudo usermod -aG dialout $USER`, then log out and in |

Still stuck? Open an [issue](https://github.com/triise80/hunter-f5-programmer/issues) and paste the text from the program.
