
## Requirements
To run this project, you need 
1. Docker
2. Docker Compose

## Setup
to start the project, use the following command
```commandline
$ make build  # will install the required images and build the project
$ make up  # will run the containers
```

## Usage
to test out the setup, open this url in your browser `http://localhost:8000/graph`  
On this url, you should find a GraphQL UI where you can test the API.

A good test example:
```graphql
{
  courses(level: "Graduate", topicName: "Engineering") {
    title,
    instructors {
    	title,
      firstName,
      lastName
    },
    topics {
      name
    }
  }
}
```
Note that the application will take around two minutes to start populating data
with actual MIT OCW course data.
