---
tags: [openapi, документація]
source: "OpenAPI Specification 3.1.0"
updated: 2026-12-16
---
[[Структура специфікації OpenAPI 3.1]], [[Зворотна сумісність змін]
## Загальні відомості

OpenAPI дозволяє документувати механізми автентифікації та авторизації, які використовуються для захисту HTTP API.

Для цього застосовується секція `components/securitySchemes`, у якій визначаються доступні схеми безпеки, та секція `security`, яка вказує, які з них повинні використовуватися під час виконання запитів.

OpenAPI підтримує декілька основних типів автентифікації: HTTP Authentication, API Key, OAuth 2.0 та OpenID Connect.

## Схеми безпеки в components/securitySchemes

### 1. HTTP Authentication

Тип `http` використовується для опису стандартних механізмів HTTP-автентифікації.

Найпоширеніші варіанти — `Bearer` та `Basic`.

**Bearer Authentication**

Використовується для передавання токена доступу в заголовку `Authorization`. Часто застосовується разом із JWT (JSON Web Token).

Приклад HTTP-запиту:

```
GET /api/users
Authorization: Bearer eyJhbGciOiJIUzI1NiJ9...
```

Опис у OpenAPI:

```
components:
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT
```

Поле `bearerFormat: JWT` вказує на очікуваний формат токена для документації. Воно не змушує сервер перевіряти JWT автоматично.

**Basic Authentication**

Передбачає передавання імені користувача та пароля в заголовку `Authorization` у форматі Base64.

```
GET /api/users
Authorization: Basic dXNlcjpwYXNzd29yZA==
```

Опис у OpenAPI:

```
components:
  securitySchemes:
    BasicAuth:
      type: http
      scheme: basic
```

Basic Authentication необхідно використовувати лише через захищене HTTPS-з'єднання, оскільки Base64 не є шифруванням.

### 2. API Key

API Key — це спеціальний ключ, який клієнт передає серверу для ідентифікації або авторизації запитів.

У OpenAPI його можна передавати трьома способами:

- `header` — через HTTP-заголовок;
    
- `query` — через параметр URL;
    
- `cookie` — через cookie.
    

Приклад передавання через заголовок:

```
GET /api/products
X-API-Key: secret-api-key
```

Опис у OpenAPI:

```
components:
  securitySchemes:
    ApiKeyAuth:
      type: apiKey
      in: header
      name: X-API-Key
```

API Key часто використовується для інтеграцій між сервісами або ідентифікації клієнтських застосунків.

Передавання секретних ключів через URL небажане, оскільки вони можуть потрапити до журналів запитів або історії браузера.

### 3. OAuth 2.0

OAuth 2.0 — це протокол авторизації, який дозволяє клієнтським застосункам отримувати обмежений доступ до ресурсів від імені користувача або власного облікового запису.

OpenAPI дозволяє описувати різні OAuth 2.0 flows (потоки авторизації).

Основні варіанти:

**Authorization Code**

Використовується, коли користувач проходить авторизацію через зовнішній сервер і надає застосунку обмежений доступ до своїх ресурсів.

Цей потік зазвичай використовується для вебзастосунків та мобільних клієнтів. Для сучасних публічних клієнтів слід застосовувати PKCE.

**Client Credentials**

Використовується для взаємодії між сервісами, коли клієнт отримує токен на основі власних облікових даних, без участі користувача.

Приклад опису:

```
components:
  securitySchemes:
    OAuth2:
      type: oauth2
      flows:
        clientCredentials:
          tokenUrl: https://auth.example.com/token
          scopes:
            read:users: Read user information
            write:users: Modify user information
```

### 4. OpenID Connect

OpenID Connect (OIDC) — це протокол автентифікації, побудований поверх OAuth 2.0.

Він дозволяє підтверджувати особу користувача та отримувати інформацію про його ідентичність через ID Token.

В OpenAPI використовується окремий тип `openIdConnect`.

Приклад:

```
components:
  securitySchemes:
    OpenID:
      type: openIdConnect
      openIdConnectUrl: https://auth.example.com/.well-known/openid-configuration
```

За вказаною адресою розміщується конфігурація OpenID Provider, яка містить інформацію про доступні кінцеві точки та підтримувані механізми автентифікації.

## Застосування безпеки та коди відповідей

Після визначення схем у `components/securitySchemes` необхідно вказати, які кінцеві точки потребують автентифікації.

Для цього використовується об'єкт `security`.

### 1. Глобальний рівень безпеки

Якщо `security` визначено на кореневому рівні специфікації, відповідні вимоги застосовуються до всіх операцій, якщо вони не перевизначені на рівні конкретного ендпоінту.

Приклад:

```
openapi: 3.1.0

components:
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT

security:
  - BearerAuth: []

paths:
  /users:
    get:
      summary: Get users
      responses:
        '200':
          description: Successful response
```

У цьому прикладі всі операції за замовчуванням вимагають передавання Bearer-токена.

### 2. Безпека на рівні окремого ендпоінту

Якщо певний ендпоінт повинен мати інші вимоги безпеки, їх можна визначити безпосередньо в його операції.

Наприклад, авторизація користувача повинна бути доступна без попереднього входу в систему.

```
paths:
  /auth/login:
    post:
      summary: User login
      security: []
      responses:
        '200':
          description: Authentication successful
```

Порожній масив `security: []` означає, що для цієї операції не потрібна автентифікація, навіть якщо вона визначена глобально.

Це корисно для публічних ендпоінтів:

- `/auth/login`;
    
- `/auth/register`;
    
- `/auth/refresh` — якщо конкретна реалізація використовує механізм оновлення токенів без автентифікації через основну схему.
    

### 3. Комбінування схем безпеки

OpenAPI дозволяє визначати декілька альтернативних схем автентифікації.

Наприклад:

```
security:
  - BearerAuth: []
  - ApiKeyAuth: []
```

Це означає, що клієнт може використати Bearer Authentication або API Key.

Якщо декілька схем вказані в одному об'єкті:

```
security:
  - BearerAuth: []
    ApiKeyAuth: []
```

це означає, що для виконання запиту потрібні обидві схеми одночасно.

Для OAuth 2.0 у відповідному масиві вказуються необхідні scopes.

## Документування помилок доступу

Для захищених ендпоінтів важливо документувати можливі помилки автентифікації та авторизації.

Основні HTTP-коди:

- `401 Unauthorized` — клієнт не надав дійсних облікових даних автентифікації. Детальніше: [[Клієнтські помилки 400, 401, 403, 404]].
    
- `403 Forbidden` — клієнт автентифікований, але не має необхідних прав для виконання операції.
    

Приклад опису:

```
paths:
  /users:
    get:
      summary: Get users
      security:
        - BearerAuth: []
      responses:
        '200':
          description: Successful response

        '401':
          description: Authentication required
          content:
            application/problem+json:
              schema:
                $ref: '#/components/schemas/ProblemDetails'

        '403':
          description: Access forbidden
          content:
            application/problem+json:
              schema:
                $ref: '#/components/schemas/ProblemDetails'
```

Для однакового формату помилок можна використовувати [[Формат помилок Problem Details RFC 9457]].

## Внутрішнє правило проєкту

Для забезпечення єдиного підходу до захисту API можна встановити такі правила:

1. Усі захищені ендпоінти використовують схему `BearerAuth`.
    
2. Для автентифікації застосовуються JWT-токени.
    
3. Публічні ендпоінти автентифікації та реєстрації явно визначають `security: []`.
    
4. Усі захищені операції документують можливі відповіді `401` та `403`.
    
5. Помилки автентифікації й авторизації повертаються у форматі `application/problem+json` відповідно до RFC 9457.
    

Приклад спільної схеми:

```
components:
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT

  schemas:
    ProblemDetails:
      type: object
      properties:
        type:
          type: string
          format: uri-reference
        title:
          type: string
        status:
          type: integer
        detail:
          type: string
        instance:
          type: string
          format: uri-reference

security:
  - BearerAuth: []
```


OpenAPI дозволяє централізовано описувати механізми безпеки API та визначати вимоги до автентифікації для кожного ендпоінту. Використання `securitySchemes` і `security` забезпечує зрозумілий контракт між клієнтом і сервером, а документування кодів `401` та `403` допомагає правильно обробляти помилки доступу.

**Джерело:** OpenAPI Specification 3.1.0, Security Scheme Object.