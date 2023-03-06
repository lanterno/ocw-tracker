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

---

## Implementation
The code for the scraper is stored in `ocw/scraper` directory.  
We use `docker-compose` and  `compose-scheduler` to run the scraper periodically.  
You can see that in the `docker-compose.yml` file. 

the line `"net.reddec.scheduler.cron=* * * * *"` is responsible for setting 
the periodicity of the scraper.
For example, to change the scheduler to be once every day, the line would 
look like this:
`"net.reddec.scheduler.cron=* * * 0 0"`


### Architectural Decisions:
It's more popular to use tools like `celery beat`, however; given the
migration to the cloud these days, I opted to leave the scheduler on the 
infrastructure layer managed by a special container.

This allows give us flexibility when deploying to the cloud as we only need 
to change compose configuration, and use different cloud services without 
changing the code.
