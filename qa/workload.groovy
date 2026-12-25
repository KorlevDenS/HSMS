import java.net.http.HttpClient
import java.net.http.HttpRequest
import java.net.http.HttpResponse
import java.time.Duration
import java.time.Instant
import groovy.json.JsonOutput
import groovy.json.JsonSlurper

// One process per stage. The JTL contains no headers, credentials or response bodies.
def client = props.computeIfAbsent('hsmsClient') {
    HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).connectTimeout(Duration.ofSeconds(4)).build()
}
long first = props.computeIfAbsent('hsmsStart'){System.currentTimeMillis()}
if (System.currentTimeMillis()-first > props.getProperty('duration').toLong()*1000) {
    SampleResult.setIgnore()
    SampleResult.setStopThread(true)
    return
}
int n=ctx.getThreadNum()
int seq=vars.getIteration()
int slot=(seq*7+n*13)%100
def profile=props.getProperty('profile')
def operation=slot<3?'risk':slot<8?'telemetry':slot<10?'alarm':slot==10?'login':slot==11?'draft':slot<32?'plan':'me'
if (profile=='telemetry' && slot<76) operation='telemetry'
if (profile=='alarm' && slot<76) operation='alarm'
if (props.getProperty('launch') && System.currentTimeMillis()-first >= 6000 &&
    props.putIfAbsent('hsmsLaunched','yes') == null) operation='launch'
def id=props.getProperty('run')+'-'+n+'-'+seq
def mid=props.getProperty('mid')
def path='/missions/'+mid
def role='crew1'
def body=null
def field
switch(operation) {
    case 'launch':
        path='/missions/'+props.getProperty('launch')+'/launch'
        role='dispatcher'
        body=[confirmWarning:true,reason:'QA under load']
        field='status'
        break
    case 'risk': path+='/risk-assessments';role='dispatcher';body=[:];field='riskScore';break
    case 'alarm': path+='/alarms';body=[externalEventId:id,eventTime:Instant.now().toString(),reason:'QA'];field='incidentId';break
    case 'telemetry': path+='/telemetry';body=[externalEventId:id,eventTime:Instant.now().toString(),lat:24.5,lon:54.1,equipmentStatus:'NORMAL'];field='event';break
    case 'plan': path+='/plan';field='missionId';break
    case 'login': path='/auth/login';body=[login:'management',password:'hsms123'];field='token';break
    case 'draft': path='/missions';role='dispatcher';body=[title:'QA '+id,zoneId:1,crewId:null,harvesterId:null,
        plannedStart:Instant.now().plusSeconds(3600).toString(),plannedEnd:Instant.now().plusSeconds(7200).toString(),
        route:[[seqNo:1,lat:24.4,lon:54.2],[seqNo:2,lat:24.5,lon:54.3]]];field='id';break
    default: path='/auth/me';field='roles';role=['security','crew1','dispatcher','management','insurance','admin'][n%6]
}
SampleResult.setSampleLabel(operation+':'+id)
def builder=HttpRequest.newBuilder(URI.create('http://127.0.0.1:'+props.getProperty('port')+'/api/v1'+path)).timeout(Duration.ofSeconds(8))
if(operation!='login') builder.header('Authorization','Bearer '+props.getProperty('token.'+role))
if(body!=null) builder.header('Content-Type','application/json').POST(HttpRequest.BodyPublishers.ofString(JsonOutput.toJson(body)))
def response=client.send(builder.build(),HttpResponse.BodyHandlers.ofString())
def data=new JsonSlurper().parseText(response.body())
boolean ok=response.statusCode() in 200..299 && data[field]!=null
if(operation=='telemetry') ok &= data.event?.externalEventId==id
if(operation=='me') ok &= data.login==role
if(operation=='launch') ok &= data.status=='ACTIVE'
if(operation=='risk') ok &= data.riskScore in 0..100
if(operation=='plan') ok &= data.missionId?.toString()==mid
SampleResult.setSuccessful(ok)
SampleResult.setResponseCode(response.statusCode().toString())
SampleResult.setResponseMessage(ok?'OK':'unexpected response')
return null
