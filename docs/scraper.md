# Scraper component

## Research
When writing a scraper, the most important point is to do research on the 
target website before any implementation.  
As I started my research, I looked into the structure of the OCW website, 
and how it constructs data into UI.  
It was soon obvious that we can easily query the API rather than digging into
the HTML that loads the page.

---

## Workflow
The scraper component is basically a script that is run periodically.   
Right now it runs every one minute (for test purposes).   
After the script is run, for each new course we receive, a new message is
sent to the message broker that in turn notifies other components about
this receipt.


## Implementation
The code for the scraper is stored in `ocw/scraper` directory.

We use celery beat 