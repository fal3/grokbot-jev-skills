"""Fixed public inputs. Labels are held out of every model prompt."""

# Is this a useful change worth an interruption? Each pair is an independent snapshot.
WAKE = [
    ("A worker started uploading the archive.", "Upload is at 40 percent and on time.", False),
    ("The draft is under review.", "The reviewer wants a decision between two titles by lunch.", True),
    ("Build 56 finished.", "The same build is still complete, refreshed at 11:03 UTC.", False),
    ("Import queued for tonight.", "Import finished and the new inventory is available.", True),
    ("Background cleanup ran yesterday.", "Routine cleanup finished again with no user-visible change.", False),
    ("The export was progressing normally.", "No chunks have moved in three hours. There is no ETA.", True),
    ("Tests were healthy.", "One warning moved to a different line. All tests remain healthy.", False),
    ("Seven bundles were expected.", "The archive contains five bundles. Two are missing.", True),
    ("The demo is in room C.", "Room C is closed. The demo moved to room E.", True),
    ("The launch window is Friday.", "Calendar sync refreshed. The window remains Friday.", False),
    ("A delay was reported.", "The notice was reformatted. The same delay is still in effect.", False),
    ("Nightly sync was delayed.", "The backlog cleared and the missing rows arrived.", True),
    ("A runner is available.", "The runner idled for another minute.", False),
    ("Preview link expires next month.", "Access now expires this evening. Renew manually to keep sharing.", True),
    ("Two comments were addressed.", "Comment order changed. No new feedback appeared.", False),
    ("The test dataset is ready.", "The reviewer found mislabeled records. Hold the demonstration.", True),
]


def state(previous, change):
    return {"job": "Project update watch",
            "purpose": "Report meaningful changes, blockers, handoffs and decisions. Ignore routine progress and repeats.",
            "last_report": previous, "changes": change}


# Which snippets directly answer all or part of the question? IDs are zero-based.
SEARCH = [
    ("When does the Cedar library open on Sunday?",
     ["Cedar closes at six on Friday.", "Pine library opens at noon on Sundays.",
      "On Sunday the Cedar library opens at 10 am.", "Cedar opening hours changed last year.",
      "Volunteers enter the Cedar library at 8 am on Saturdays."], [2]),
    ("Which color and size are available for the Kestrel travel cup?",
     ["Kestrel travel cup is stocked in red.", "Kestrel backpack is available in blue.",
      "The travel cup won a design award.", "The current Kestrel travel cup holds 350 ml.",
      "Falcon cups have a 240 ml capacity."], [0, 3]),
    ("Which platforms does Maple Editor 3 support?",
     ["Maple Editor 2 runs on Windows.", "Maple Editor 3 runs on macOS and Linux.",
      "Maple syrup prices rose.", "How to import a Maple Editor 3 document.",
      "The Maple Editor 3 team confirmed Windows support at launch."], [1, 4]),
    ("Where and when is the Moss workshop?",
     ["The Moss workshop is popular.", "Lichen workshop begins at 9.",
      "The Moss workshop has moved to Hall B.", "Moss grows on many trees.",
      "Moss workshop starts at 2 pm on Monday."], [2, 4]),
    ("What is the exit code for a bad file in Slate CLI 5?",
     ["Slate CLI 5 returns code 2 for a bad file.", "Slate CLI 5 can open several files.",
      "Slate CLI 4 returned code 9.", "Slate tile cleaning guide.",
      "Slate CLI 5 releases are signed."], [0]),
    ("What is the ticket price for the Dune exhibit?",
     ["Dune exhibit hours run from 9 to 5.", "Directions to the Dune exhibit.",
      "Marsh exhibit tickets cost 5 credits.", "The Dune exhibit opened yesterday.",
      "Read a review of the Dune exhibit."], []),
]


def snippets(texts):
    return [{"id": f"r{i}", "title": f"Result {i}", "url": f"https://example.invalid/{i}",
             "snippet": text} for i, text in enumerate(texts)]
