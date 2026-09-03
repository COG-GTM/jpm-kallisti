# Access Control on Kallisti API

The Kallisti API enables disruptive activities such as terminating
infrastructure for the critical process of chaos experiments, hence in highly
regulated environments we need to ensure there is a robust access control
mechanism.

Kallisti delegates user management and the generation of access token to
external identity providers in order to meet the control requirements it
typically operates in. There are two ways of protecting Kallisti API using such
external identity providers.

> **Note**
>
> Kallisti fails closed: the process refuses to start unless JWT verification
> is configured (`KALLISTI_AUTH_JWKS_URI` and `KALLISTI_AUTH_JWT_AUDIENCE`) or
> a custom authentication class is supplied through `KALLISTI_API_AUTH_CLASS`.
> Requests that do not carry an authenticated user are rejected by the default
> permission class `kallisti.permissions.AuthenticatedUserPermission`.
>
> For local development only, `KALLISTI_ALLOW_UNAUTHENTICATED_API=true`
> disables these startup checks. Never set it where Kallisti holds credentials
> for chaos tests.

## Built-in JWT Verification Authentication Class 

There is a built-in authentication class that verifies JWT in the authentication
header upon a request to Kallisti APIs. The token issuer can be any custom
OAuth2/OIDC service or other public user management services such as AWS
Cognito, Okta, Firebase and Auth0.

#### How to Setup

These two environment variables need to be exported for Kallisti's process or
set in the `kallisti/config/settings.py` file:

* `KALLISTI_AUTH_JWKS_URI`: Endpoint to the JWK (JSON Web Key) list.
* `KALLISTI_AUTH_JWT_AUDIENCE`: Audience for the token to be verified on. For
  OIDC this is usually the client ID.
  
Additional parameters can be used in the same `settings.py` file as below for
configuring the authentication on Swagger UI:

* `KALLISTI_AUTH_JWT_TOKEN_URL`: OAuth2 token endpoint.
* `KALLISTI_AUTH_URL`: OAuth2 authentication endpoinit.
* `KALLISTI_AUTH_TOKEN_NAME`: OAuth2 token parameter name. (for `x-tokenName`)
* `KALLISTI_AUTH_CLIENT_ID`: OAuth2 client ID.
* `KALLISTI_AUTH_CLIENT_SECRET`: OAuth2 client secret.

## Custom Authentication Class

In the case where custom authentication type is desired for protecting Kallisti
API, a custom authentication class can be used.

#### How to Setup

Export the dotted path of the custom authentication class as
`KALLISTI_API_AUTH_CLASS` for Kallisti's process:

```
export KALLISTI_API_AUTH_CLASS=mypackage.auth.MyCustomAuthClass
```

The parameters for configuring the authentication on Swagger UI can also be used
for the case of custom authentication class.

## Additional Permission

If more granular access control is desired, export the dotted path of a custom
permission class as `KALLISTI_API_PERMISSION_CLASS`:

```
export KALLISTI_API_PERMISSION_CLASS=mypackage.permissions.MyCustomPermissionClass
```
