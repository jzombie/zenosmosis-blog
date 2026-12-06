# {{ .Title }}

> {{ with .Description }}{{ . }}{{ else }}{{ .Summary | plainify }}{{ end }}

{{ $pub := .Date.UTC.Format "2006-01-02" }}{{ $mod := .Lastmod.UTC.Format "2006-01-02" }}Published: {{ $pub }}
{{ if and (not .Date.IsZero) (.Lastmod.After .Date) (ne $pub $mod) }}Updated: {{ $mod }}
{{ end }}Source: {{ .Permalink }}
{{ with .Params.tags }}Tags: {{ delimit . ", " }}{{ end }}

{{ .RawContent }}
