# #302 – Är skillnaden mellan tall och gran kvar inom de tre jämförbara grupperna?

PR #301 (mergad och godkänd, Actions 48762709362) fann att **tre år×20 km-block-grupper** nådde minst 30 giltiga avverkningsceller för vardera trädslag. Endast **246 av 529** grandominerade celler ingick i de jämförbara grupperna.

Detta steg läser #301:s **verkliga geodatarapport som GitHub Actions-artifact**, inte konstruerade data. Det redovisar varje år×block-grupps genomsnittsålder för tall respektive gran, differens och cellantal samt ett deskriptivt medel av de tre differenserna och ett alternativ viktat med den mindre av respektive gruppstorlek. Två viktningar för känslighet, inte oberoende inferens.

Begränsning: Sammanlagt tre jämförelsegrupper kan vara geografiskt korrelerade. 2010 års AGE- och trädslagsraster är modellerade; slutavverkning är inte åtskild från andra åtgärder. Historisk SIS-validitet är inte verifierad. Ingen konfidensgräns eller fältbaserad ålder härleds. **Även en positiv differens i alla tre grupper är inte ensam grund för en separat granparameter i V3/V4.**
