"""Course sources.

Each module here knows how to talk to one kind of upstream catalogue and yields
plain dicts. Adding a provider should mean adding a module (or, for platforms
that share an API shape, an entry in an existing one) -- never touching the
parser.
"""
