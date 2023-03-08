# API component

## Implementation
Using FastAPI, Strawberry GraphQL, and PostgreSQL makes this 
component an attempt at utilising some new technologies,
and python libraries.

## Example usage
http://localhost:8000/graph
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

## Improvements
1. Improve the database design and abstraction layers
2. Add filters on all the fields on the API
3. Add generic search on the API `?q=random words`
