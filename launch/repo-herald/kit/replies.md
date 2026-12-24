# Prepared replies

Starting points, not scripts. Adapt each answer to the person asking.

## Is this a spam tool?

No. It cannot post anything. It limits you to one place per day, and tells you which communities do not want project posts.

## Where does the data come from?

From the pages listed in sources.json, each with the date it was checked. When I found no source, it says "unknown". Corrections are welcome.

## Does it scrape Reddit?

No. The data is a curated file. There is an optional mode that uses Reddit's official API with your own credentials.

## Why does it exist twice, in Python and JavaScript?

So the web version needs no server. 300 golden cases check that both write exactly the same files.

## How is this different from what already exists?

Lists of places to promote a project give you the same links for every project. This one reads your repository, picks the places that fit it, shows each rule with its source and date, and tells you where not to post.

## Why did you make it?

I publish small open source projects and never knew where to show them. Every community has different rules, and breaking one gets your post removed, so I put the rules in one place.

## Is it ready to use?

Developers who are about to show a project for the first time and do not want to spam. It is a first version with 110 places in it.

## How do I try it?

Demo: https://joeldin.github.io/repo-herald/
   Install: pipx install https://github.com/JoelDin/repo-herald/archive/refs/heads/main.zip
   Source code: https://github.com/JoelDin/repo-herald

## Why Python?

[One honest sentence: what it made easy and what it made harder.]

## Does it collect any data?

[Check the code before answering. Say exactly what it stores and which servers it contacts.]

## Did you use AI to build it?

[Tell the truth, with detail: what you used it for and how you reviewed the result. Hiding it costs more than saying it.]

## It does not work on my machine.

Thanks for trying it. Which system and version are you on, and what do you see? I will look at it today: https://github.com/JoelDin/repo-herald/issues

## Can you add X?

Good idea. Would you open an issue describing how you would use it? https://github.com/JoelDin/repo-herald/issues

## Can I use it at work or modify it?

Yes. It is under the MIT licence, so you can use, change and share it as long as you follow its terms.

## This is pointless, or badly made.

Thank the person for the part that is true, answer it with facts and stop there. Do not argue. If there is nothing true in it, do not answer.
