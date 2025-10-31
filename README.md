# Goodreads Tracker

A simple tool to track your reading progress from a Goodreads review and generate a visual projection of your finish date.

## What it does

- Reads progress entries from the reading timeline on a Goodreads review page.
- Creates a chart showing your actual progress and a projection to finish the book.
- Saves the chart as a PNG image in the project's data folder.
- Shows helpful summary information in the terminal (estimated total pages, average pace, projected finish date).

## How to use (easy steps)

1. Open the project folder.
2. Run the tracker script.
3. When prompted, paste the link to the Goodreads review page and press ENTER.
4. A browser window will open. Make sure you are logged into Goodreads.
5. When the page is fully loaded and you can see your timeline, return to the terminal and press ENTER to continue.
6. Wait while the chart is generated. Repeat with more links or type `sair` to exit.

## Where to find the result

- The generated image is saved in the `data/` folder inside the project.
- Filenames are created from the book title (special characters removed).

## What the chart shows

- Your actual reading progress (pages over time).
- A dashed line showing the projection to the finish date.
- A vertical line marking the projected finish date.
- Terminal messages summarizing totals and pace.

## Tips

- Use the review page that contains your personal reading timeline.
- Ensure you are logged in to Goodreads when the browser opens.
- If no progress entries are found, the script will inform you.

Enjoy visualizing your reading progress!
