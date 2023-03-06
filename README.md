# OCW course tracker
This project tracks new courses in the OCW platform.  
It checks for the latest 10 courses across all departments, and stores
their general information into the Database.

## Architecture
![ocw-tracker.png](./docs/ocw-tracker.png)

As you can see in the graph, there's three main components, one message bus, and one DB.

### Scrapper
Based on a cron schedule -e.g. midnight- a new job is run to scrap OCW.mit.edu, and check for new courses.  
For each new course, a new message is published on the message bus containing course data.

### Parsers
These are workers that listen on the message bus for new messages.  
For each new message, they attempt to parse the content into a structured form.

The result is then stored in a SQL database.

### Course API
The user interface; a restful API queryable by the user, and provides a basic direct interface
into the database. This component is mainly a search engine on the database.
