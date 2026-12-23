Shader "BRMobile/Avatar/HairSpecial" {
	Properties {
		_MainTex ("Base (RGBA))", 2D) = "white" {}
		_Shininess ("Shininess", Range(0.03, 1)) = 0.078125
		_SpecularColor ("Specular Color (RGBA)", Vector) = (1,1,1,1)
		_SpecularMask ("Specular Mask", 2D) = "white" {}
		_Cutoff ("Alpha cutoff", Range(0, 1)) = 0.5
		_AmbientLight ("Ambient", Range(0, 1)) = 0.2
		_VFXTex ("VFXTex", 2D) = "black" {}
		_VFXColorTex ("VFXTexColor", Vector) = (0.5,0.5,0.5,1)
		[MaterialToggle] _VFXRGBAlpha ("VFXRGB/Alpha", Float) = 0
		_VFXUVAnimtex ("VFXUVanim+Instensity+0", Vector) = (0,0,1,0)
		_VFXDisTex ("VFXDisTex", 2D) = "white" {}
		_VFXUVAnimdistex ("VFXDisUVanim+power+0", Vector) = (0,0,0.1,0)
		_VFXMask ("VFXMask", 2D) = "white" {}
		_RimColor ("Rim Color", Vector) = (1,1,1,1)
		_RimPower ("Rim Power", Range(-20, 20)) = 4
		[HideInInspector] _AlphaMask ("Alpha Mask", Float) = 1
		[HideInInspector] _CharaSpectatorColor ("SpectatorColor", Vector) = (0,0,0,0)
	}
	//DummyShaderTextExporter
	SubShader{
		Tags { "RenderType"="Opaque" }
		LOD 200

		Pass
		{
			HLSLPROGRAM
			#pragma vertex vert
			#pragma fragment frag

			float4x4 unity_ObjectToWorld;
			float4x4 unity_MatrixVP;
			float4 _MainTex_ST;

			struct Vertex_Stage_Input
			{
				float4 pos : POSITION;
				float2 uv : TEXCOORD0;
			};

			struct Vertex_Stage_Output
			{
				float2 uv : TEXCOORD0;
				float4 pos : SV_POSITION;
			};

			Vertex_Stage_Output vert(Vertex_Stage_Input input)
			{
				Vertex_Stage_Output output;
				output.uv = (input.uv.xy * _MainTex_ST.xy) + _MainTex_ST.zw;
				output.pos = mul(unity_MatrixVP, mul(unity_ObjectToWorld, input.pos));
				return output;
			}

			Texture2D<float4> _MainTex;
			SamplerState sampler_MainTex;

			struct Fragment_Stage_Input
			{
				float2 uv : TEXCOORD0;
			};

			float4 frag(Fragment_Stage_Input input) : SV_TARGET
			{
				return _MainTex.Sample(sampler_MainTex, input.uv.xy);
			}

			ENDHLSL
		}
	}
	Fallback "BRMobile/VertexLit"
}